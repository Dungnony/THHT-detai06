"""Chạy tự động sáu ca kiểm thử của Chủ đề 06 và lưu bằng chứng (YC09).

  python demo/run.py            # dùng docker compose (mặc định)
  python demo/run.py --local    # dùng dev/local_stack.py (Linux, không Docker)

Điều kiện: hệ thống đang chạy, queue tuition.create trống, có đúng một worker.
Kết quả: evidence/<mã lượt>/results.json và events.log
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TZ = timezone(timedelta(hours=7))
ACADEMIC, FINANCE = "http://localhost:8000", "http://localhost:8001"
MQ_API, MQ_AUTH = "http://localhost:15672", ("tuition_demo", "local_demo_only")
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LOCAL = False
RUN = datetime.now(TZ).strftime("%Y%m%d-%H%M%S")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def now():
    return datetime.now(TZ).isoformat(timespec="milliseconds")


def http(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with OPENER.open(req, timeout=15) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, OSError) as e:
        return None, {"error": type(e).__name__}


def queue():
    req = urllib.request.Request(f"{MQ_API}/api/queues/%2F/tuition.create")
    req.add_header("Authorization", "Basic " + base64.b64encode(":".join(MQ_AUTH).encode()).decode())
    try:
        with OPENER.open(req, timeout=5) as r:
            q = json.loads(r.read())
        return {"ready": q.get("messages_ready", 0), "unacked": q.get("messages_unacknowledged", 0),
                "consumers": q.get("consumers", 0), "at": now()}
    except Exception as e:
        return {"error": type(e).__name__, "at": now()}


def wait_queue(pred, timeout=40):
    end = time.time() + timeout
    while True:
        q = queue()
        if ("error" not in q and pred(q)) or time.time() > end:
            return q
        time.sleep(1)


def ctl(action, *services):
    cmd = ([sys.executable, "dev/local_stack.py", action, *services] if LOCAL
           else ["docker", "compose", action, *services])
    print("   $", " ".join(cmd[1:] if LOCAL else cmd))
    subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True)
    if not LOCAL and action in ("start", "restart") and "rabbitmq" in services:
        time.sleep(3)
        wait_queue(lambda q: True, 90)


def payload(tag, amount=10_000_000):
    return {"request_id": f"RUN-{RUN}-{tag}", "student_id": f"SV{abs(hash(tag)) % 900000 + 100000}",
            "semester": "2026-1", "amount_vnd": amount}


def wait_charge(rid, timeout=30):
    end = time.time() + timeout
    while True:
        code, body = http("GET", f"{FINANCE}/charges/{rid}")
        if code == 200 or time.time() > end:
            return code, body
        time.sleep(0.5)


def log_lines(rid):
    out = []
    folder = os.path.join(ROOT, "logs")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            out += [line.rstrip("\n") for line in f if rid in line]
    return out


def events(rid, service="finance-worker"):
    evs = []
    for line in log_lines(rid):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("service") == service:
            evs.append(e["event"])
    return evs


def case(results, no, name, checks, data):
    ok = all(v for _, v in checks)
    results.append({"ca": no, "ten": name, "dat": ok,
                    "tieu_chi": [{"mo_ta": d, "dat": bool(v)} for d, v in checks], "du_lieu": data})
    print(f"Ca {no} – {name}: {'ĐẠT' if ok else 'CHƯA ĐẠT'}")
    for d, v in checks:
        print(f"   [{'PASS' if v else 'FAIL'}] {d}")


def main():
    global LOCAL
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    LOCAL = ap.parse_args().local
    q = wait_queue(lambda q: q["consumers"] == 1, 20)
    if "error" in q or q["ready"] or q["unacked"] or q["consumers"] != 1:
        sys.exit(f"Cần queue trống và đúng 1 worker trước khi chạy: {q}")
    results, ids = [], []

    # Ca 1 – REST bình thường
    p = payload("C1")
    ids.append(p["request_id"])
    c, b = http("POST", f"{ACADEMIC}/sync/tuition", p)
    g, ch = http("GET", f"{FINANCE}/charges/{p['request_id']}")
    bad_c, _ = http("POST", f"{ACADEMIC}/sync/tuition", {**payload("C1-AM"), "amount_vnd": -1})
    bad_g, _ = http("GET", f"{FINANCE}/charges/{p['request_id']}-AM")
    case(results, 1, "REST đồng bộ, Finance bình thường",
         [("POST /sync/tuition trả 201", c == 201),
          ("GET trả đúng sinh viên, học kỳ, số tiền", g == 200 and all(ch.get(k) == p[k] for k in p)),
          ("Số tiền âm trả 422 và không tạo khoản thu", bad_c == 422 and bad_g == 404)],
         {"payload": p, "response": b, "charge": ch})

    # Ca 2 – async bình thường
    p = payload("C2")
    ids.append(p["request_id"])
    c, b = http("POST", f"{ACADEMIC}/async/tuition", p)
    g, ch = wait_charge(p["request_id"])
    time.sleep(0.5)
    case(results, 2, "RabbitMQ bất đồng bộ, Finance bình thường",
         [("POST /async/tuition trả 202 kèm confirmed_at", c == 202 and bool(b.get("confirmed_at"))),
          ("Worker ghi log created", "created" in events(p["request_id"])),
          ("Tìm được khoản thu cùng ID", g == 200)],
         {"payload": p, "response": b, "charge": ch})

    # Ca 3 – Finance gián đoạn
    ctl("stop", "finance-api", "finance-worker")
    wait_queue(lambda q: q["consumers"] == 0)
    p = payload("C3-REST")
    ids.append(p["request_id"])
    rc, rb = http("POST", f"{ACADEMIC}/sync/tuition", p)
    ca3 = []
    for i in range(1, 4):
        p = payload(f"C3-A{i}", 9_000_000 + i)
        ids.append(p["request_id"])
        c, b = http("POST", f"{ACADEMIC}/async/tuition", p)
        ca3.append({"payload": p, "http": c, "sent_at": b.get("sent_at")})
    q3 = wait_queue(lambda q: q["ready"] == 3)
    case(results, 3, "Finance tạm ngừng",
         [("REST trả 503 hoặc 504", rc in (503, 504)),
          ("Ba lần gửi async trả 202", [x["http"] for x in ca3] == [202] * 3),
          ("Queue Ready = 3, Consumers = 0", q3.get("ready") == 3 and q3.get("consumers") == 0)],
         {"rest": {"http": rc, "body": rb}, "async": ca3, "queue": q3})

    # Ca 4 – khôi phục
    ctl("start", "finance-api", "finance-worker")
    q4 = wait_queue(lambda q: q["ready"] == 0 and q["unacked"] == 0 and q["consumers"] == 1, 60)
    found = [wait_charge(x["payload"]["request_id"])[0] for x in ca3]
    case(results, 4, "Khôi phục xử lý",
         [("Tra đủ ba ID mà không gửi lại", found == [200] * 3),
          ("Ready = 0 và Unacked = 0", q4.get("ready") == 0 and q4.get("unacked") == 0)],
         {"get": found, "queue": q4})

    # Ca 5 – lưu bền qua restart broker
    ctl("stop", "finance-worker")
    wait_queue(lambda q: q["consumers"] == 0)
    p = payload("C5")
    ids.append(p["request_id"])
    c, b = http("POST", f"{ACADEMIC}/async/tuition", p)
    before = wait_queue(lambda q: q["ready"] == 1)
    if LOCAL:
        ctl("stop", "rabbitmq")
        ctl("start", "rabbitmq")
    else:
        ctl("restart", "rabbitmq")
    after = wait_queue(lambda q: q["ready"] == 1, 90)
    ctl("start", "finance-worker")
    g, ch = wait_charge(p["request_id"], 60)
    case(results, 5, "Lưu thông điệp bền vững",
         [("Gửi async trả 202", c == 202),
          ("Thông điệp vẫn chờ sau khi restart broker", before.get("ready") == 1 and after.get("ready") == 1),
          ("Worker ghi khoản thu khi chạy lại", g == 200)],
         {"queue_truoc": before, "queue_sau_restart": after, "charge": ch})

    # Ca 6 – xử lý lặp
    wait_queue(lambda q: q["consumers"] == 1, 30)
    p = payload("C6")
    ids.append(p["request_id"])
    codes = [http("POST", f"{ACADEMIC}/async/tuition", p)[0] for _ in range(2)]
    wait_charge(p["request_id"])
    end = time.time() + 20
    while len([e for e in events(p["request_id"]) if e in ("created", "duplicate")]) < 2 and time.time() < end:
        time.sleep(0.5)
    evs = events(p["request_id"])
    rows = len(http("GET", f"{FINANCE}/charges?prefix={p['request_id']}")[1])
    conflict, _ = http("POST", f"{ACADEMIC}/sync/tuition", {**p, "amount_vnd": p["amount_vnd"] + 1})
    case(results, 6, "Xử lý lặp",
         [("Hai lần gửi đều trả 202", codes == [202, 202]),
          ("Một dòng khoản thu", rows == 1),
          ("Một log created và một duplicate", evs.count("created") == 1 and evs.count("duplicate") == 1),
          ("REST cùng ID khác dữ liệu trả 409", conflict == 409)],
         {"events": evs, "rows": rows, "rest_conflict": conflict})

    folder = os.path.join(ROOT, "evidence", RUN)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "results.json"), "w", encoding="utf-8") as f:
        json.dump({"run": RUN, "mode": "local" if LOCAL else "docker", "cases": results}, f,
                  ensure_ascii=False, indent=2)
    with open(os.path.join(folder, "events.log"), "w", encoding="utf-8") as f:
        for rid in ids:
            f.write("\n".join(log_lines(rid)) + "\n")
    print(f"\n{sum(r['dat'] for r in results)}/6 ca đạt. Bằng chứng: {folder}")


if __name__ == "__main__":
    main()
