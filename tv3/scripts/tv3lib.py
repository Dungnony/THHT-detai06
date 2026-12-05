"""Thư viện dùng chung cho các script kiểm thử của TV3.

Chỉ dùng thư viện chuẩn Python và chỉ giao tiếp với hệ thống qua:
  - HTTP API của Academic / Finance,
  - RabbitMQ Management API,
  - các lệnh điều khiển khai báo trong config.json (docker compose, chạy trong thư mục compose_dir).
Không import hay sửa mã nguồn chung; khi mã nguồn đổi chỗ, chỉ cần sửa config.json.
"""
import json
import os
import random
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
TV3_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(TV3_DIR)
TZ = timezone(timedelta(hours=7))

CONFIG_PATH = os.environ.get("TV3_CONFIG") or os.path.join(HERE, "config.json")
with open(CONFIG_PATH, encoding="utf-8") as _f:
    CFG = json.load(_f)
# Thư mục chứa compose.yaml của hệ thống cần kiểm thử (mã nguồn chung của nhóm).
COMPOSE_DIR = os.path.normpath(os.path.join(ROOT, CFG.get("compose_dir", ".")))

# Mọi đích đều ở máy cục bộ -> bỏ qua proxy hệ thống.
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------- thời gian, ID
def now() -> str:
    return datetime.now(TZ).isoformat(timespec="milliseconds")


def parse_ts(s: str | None):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def ms_between(a: str | None, b: str | None):
    ta, tb = parse_ts(a), parse_ts(b)
    if ta is None or tb is None:
        return None
    return round((tb - ta).total_seconds() * 1000)


def new_id(tag: str) -> str:
    stamp = datetime.now(TZ).strftime("%m%d%H%M%S")
    return f"TV3-{tag}-{stamp}-{random.randint(100, 999)}"


def payload(request_id: str, amount: int | None = None, student: str | None = None) -> dict:
    return {
        "request_id": request_id,
        "student_id": student or f"SV{random.randint(100000, 999999)}",
        "semester": "2026-1",
        "amount_vnd": amount or random.choice([8_500_000, 9_750_000, 12_000_000, 14_250_000]),
    }


# ---------------------------------------------------------------- HTTP
def http(method: str, url: str, body: dict | None = None, timeout: float = 15):
    """Trả về (mã HTTP hoặc None nếu không kết nối được, nội dung, thời gian ms)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    except (urllib.error.URLError, OSError) as e:
        return None, {"error": f"{type(e).__name__}: {getattr(e, 'reason', e)}"}, round((time.perf_counter() - t0) * 1000)
    elapsed = round((time.perf_counter() - t0) * 1000)
    try:
        return code, json.loads(raw), elapsed
    except ValueError:
        return code, {"raw": raw.decode(errors="replace")[:500]}, elapsed


def _url(base_key: str, path_key: str, **kw) -> str:
    path = CFG["paths"][path_key]
    for k, v in kw.items():
        path = path.replace("{" + k + "}", urllib.parse.quote(str(v), safe=""))
    return CFG["urls"][base_key].rstrip("/") + path


def send_sync(p: dict):
    return http("POST", _url("academic", "sync"), p)


def send_async(p: dict):
    return http("POST", _url("academic", "async"), p)


def rest_finance_direct(p: dict):
    return http("POST", _url("finance", "create_charge"), p)


def get_charge(request_id: str):
    return http("GET", _url("finance", "get_charge", request_id=request_id))


def wait_finance_ready(timeout: float = 30) -> bool:
    """Chờ Finance API trả lời HTTP (bất kỳ mã nào). Cần sau khi tạo lại container:
    container đã 'Started' nhưng uvicorn có thể chưa nghe cổng."""
    end = time.time() + timeout
    while time.time() < end:
        code, _, _ = http("GET", CFG["urls"]["finance"].rstrip("/") + "/docs", timeout=3)
        if code is not None:
            return True
        time.sleep(0.5)
    return False


def wait_charge(request_id: str, timeout: float = 20):
    end = time.time() + timeout
    while True:
        code, body, _ = get_charge(request_id)
        if code == 200 or time.time() > end:
            return code, body
        time.sleep(0.5)


def compare(expected: dict, actual: dict | None) -> list[str]:
    """Danh sách trường lệch giữa payload đã gửi và khoản thu Finance trả về."""
    if not isinstance(actual, dict):
        return ["không có bản ghi"]
    return [k for k in ("student_id", "semester", "amount_vnd") if actual.get(k) != expected.get(k)]


# ---------------------------------------------------------------- RabbitMQ
def queue_state() -> dict:
    rq = CFG["rabbitmq"]
    url = (rq["api"].rstrip("/") + "/api/queues/" + urllib.parse.quote(rq["vhost"], safe="")
           + "/" + urllib.parse.quote(rq["queue"], safe=""))
    req = urllib.request.Request(url)
    import base64
    token = base64.b64encode(f"{rq['user']}:{rq['password']}".encode()).decode()
    req.add_header("Authorization", "Basic " + token)
    try:
        with _OPENER.open(req, timeout=5) as r:
            q = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"at": now(), "exists": False, "ready": 0, "unacked": 0, "consumers": 0}
        return {"at": now(), "error": f"HTTP {e.code}"}
    except (urllib.error.URLError, OSError) as e:
        return {"at": now(), "error": f"{type(e).__name__}"}
    return {"at": now(), "exists": True, "durable": q.get("durable"),
            "ready": q.get("messages_ready", 0), "unacked": q.get("messages_unacknowledged", 0),
            "consumers": q.get("consumers", 0)}


def wait_queue(pred, timeout: float = 30, label: str = "") -> dict:
    """Chờ tới khi pred(state) đúng. Management API cập nhật số liệu theo chu kỳ ~5 giây."""
    end = time.time() + timeout
    st = queue_state()
    while not (("error" not in st) and pred(st)):
        if time.time() > end:
            st["timeout"] = True
            print(f"   ! Hết {timeout}s chờ queue {label}: {st}")
            return st
        time.sleep(1)
        st = queue_state()
    return st


# ---------------------------------------------------------------- điều khiển service
def _expand(template: list[str], subs: dict) -> list[str]:
    out = []
    for part in template:
        if part == "{services}":
            out.extend(subs.get("services", []))
            continue
        for k, v in subs.items():
            if isinstance(v, str):
                part = part.replace("{" + k + "}", v)
        out.append(part)
    return out


def run_cmd(key: str, extra_env: dict | None = None, check: bool = False, **subs):
    template = CFG["commands"].get(key)
    if not template:
        return None
    subs.setdefault("python", sys.executable)
    cmd = _expand(template, subs)
    env = {**os.environ, **(extra_env or {})}
    r = subprocess.run(cmd, cwd=COMPOSE_DIR, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"Lệnh lỗi ({r.returncode}): {' '.join(cmd)}\n{r.stderr}")
    return r


def svc(key: str) -> str:
    return CFG["services"][key]


def control(action: str, *service_keys: str, extra_env: dict | None = None):
    names = [svc(k) for k in service_keys]
    print(f"   $ {action} {' '.join(names)}")
    return run_cmd(action, extra_env=extra_env, check=True, services=names)


def count_rows(request_id: str):
    r = run_cmd("count_rows", request_id=request_id, db_path=CFG["database"]["path"],
                table=CFG["database"]["table"])
    if r is None or r.returncode != 0:
        return None
    try:
        return int(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None


def service_events(service_key: str, request_id: str) -> list[dict]:
    """Các sự kiện log JSON của một service có request_id đúng bằng request_id.
    Dòng không phải JSON (log truy cập của uvicorn...) bị bỏ qua."""
    r = run_cmd("logs", service=svc(service_key))
    if r is None:
        return []
    events = []
    for line in r.stdout.splitlines():
        if request_id not in line:
            continue
        i = line.find("{")
        if i < 0:
            continue
        try:
            e = json.loads(line[i:])
        except ValueError:
            continue
        if e.get("request_id") == request_id:
            events.append(e)
    return events


def worker_events(request_id: str) -> list[dict]:
    return service_events("finance_worker", request_id)


def commit_at(request_id: str) -> str | None:
    """Mốc processed_at (ghi sau commit) trong log Finance: finance-api cho REST, finance-worker cho RabbitMQ.
    Mã chung không lưu processed_at trong bảng, chỉ ghi vào log sự kiện 'created'."""
    for key in ("finance_api", "finance_worker"):
        for e in service_events(key, request_id):
            if e.get("event") == "created" and e.get("processed_at"):
                return e["processed_at"]
    return None


def event_name(e: dict) -> str:
    if "event" in e:
        return e["event"]
    raw = e.get("raw", "").lower()
    for word in ("duplicate", "conflict", "created", "received", "rejected"):
        if word in raw:
            return word
    return "?"


def wait_events(request_id: str, names: set, count: int, timeout: float = 20) -> list[dict]:
    end = time.time() + timeout
    while True:
        evs = worker_events(request_id)
        if sum(1 for e in evs if event_name(e) in names) >= count or time.time() > end:
            return evs
        time.sleep(0.5)


def health() -> dict:
    a = http("GET", CFG["urls"]["academic"].rstrip("/") + "/docs", timeout=5)[0]
    f = http("GET", CFG["urls"]["finance"].rstrip("/") + "/docs", timeout=5)[0]
    return {"academic_docs": a, "finance_docs": f}


# ---------------------------------------------------------------- bằng chứng
def save_evidence(case: str, results: dict, extras: dict | None = None) -> str:
    stamp = datetime.now(TZ).strftime("%Y%m%d-%H%M%S")
    folder = os.path.join(TV3_DIR, "bang-chung", case, stamp)
    os.makedirs(folder, exist_ok=True)
    results = {"case": case, "saved_at": now(), "config": os.path.basename(CONFIG_PATH), **results}
    with open(os.path.join(folder, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    for name, text in (extras or {}).items():
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(text)
    with open(os.path.join(TV3_DIR, "bang-chung", case, "latest.txt"), "w", encoding="utf-8") as f:
        f.write(stamp)
    return folder


def logs_text(request_ids: list[str]) -> str:
    lines = []
    for rid in request_ids:
        for e in worker_events(rid):
            lines.append(json.dumps(e, ensure_ascii=False))
    return "\n".join(lines) + "\n"


def check(results: list, name: str, ok: bool, detail: str = "") -> bool:
    results.append({"tieu_chi": name, "dat": bool(ok), "chi_tiet": detail})
    print(f"   [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    return ok


def summary(checks: list) -> str:
    passed = sum(1 for c in checks if c["dat"])
    verdict = "ĐẠT" if passed == len(checks) else "CHƯA ĐẠT"
    print(f"\n=> {verdict}: {passed}/{len(checks)} tiêu chí")
    return verdict
