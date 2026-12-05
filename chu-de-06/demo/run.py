"""Six end-to-end scenarios for the local Docker Compose project."""
import json
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
RUN = uuid4().hex[:10]
ACADEMIC = "http://127.0.0.1:8000"
FINANCE = "http://127.0.0.1:8001"
REPORT = []


def compose(*args, capture=False):
    result = subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True,
                            capture_output=capture, text=True, encoding="utf-8",
                            errors="replace", timeout=120)
    return result.stdout


def api(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=15) as res:
            return res.status, json.load(res)
    except HTTPError as err:
        return err.code, json.load(err)


def wait(label, fn, timeout=100):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            result = fn()
            if result:
                return result
        except (OSError, URLError, subprocess.CalledProcessError):
            pass
        time.sleep(1)
    raise RuntimeError("Hết thời gian chờ: " + label)


def send(mode, suffix, expected):
    key = RUN + "-" + suffix
    body = dict(request_id=key, student_id="SV001", semester="2026-1", amount_vnd=1500000)
    code, response = api(ACADEMIC + "/" + mode + "/tuition", body)
    REPORT.append(dict(action=mode, http=code, response=response))
    if code not in expected:
        raise RuntimeError(f"{mode} {key}: HTTP {code}, {response}")
    return key


def verify_row(key):
    def read():
        code, row = api(FINANCE + "/charges/" + key)
        return row if code == 200 else None
    row = wait(key, read)
    assert row["request_id"] == key and row["amount_vnd"] == 1500000
    REPORT.append({"charge": row})


def queues():
    output = compose("exec", "-T", "rabbitmq", "rabbitmqctl", "-q", "list_queues",
                     "name", "messages_ready", "messages_unacknowledged", "consumers", capture=True)
    for line in output.splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[0] == "tuition.create":
            return tuple(map(int, fields[1:]))
    return None


def queue_state(ready, consumers):
    target = (ready, 0, consumers)
    wait(str(target), lambda: queues() == target)
    REPORT.append(dict(ready=ready, unacked=0, consumers=consumers))


def run():
    wait("Academic", lambda: api(ACADEMIC + "/health")[0] == 200)
    wait("Finance", lambda: api(FINANCE + "/health")[0] == 200)
    queue_state(0, 1)
    print("1. REST bình thường", flush=True)
    verify_row(send("sync", "S01", {201}))
    print("2. RabbitMQ bình thường", flush=True)
    verify_row(send("async", "A01", {202}))
    print("3. Dừng Finance và gửi yêu cầu", flush=True)
    compose("stop", "finance-api", "finance-worker")
    send("sync", "DOWN", {503, 504})
    backlog = [send("async", f"Q{i}", {202}) for i in range(3)]
    queue_state(3, 0)
    print("4. Phục hồi và đối chiếu ba khoản thu", flush=True)
    compose("start", "finance-api", "finance-worker")
    for key in backlog:
        verify_row(key)
    queue_state(0, 1)
    print("5. Kiểm tra persistence qua lần khởi động lại broker", flush=True)
    compose("stop", "finance-worker")
    pending = send("async", "P01", {202})
    queue_state(1, 0)
    compose("restart", "rabbitmq")
    queue_state(1, 0)
    compose("start", "finance-worker")
    verify_row(pending)
    print("6. Gửi cùng yêu cầu hai lần", flush=True)
    key = send("async", "D01", {202})
    send("async", "D01", {202})
    verify_row(key)
    queue_state(0, 1)
    output = compose("logs", "--no-color", "--no-log-prefix", "finance-worker", capture=True)
    events = []
    for line in output.splitlines():
        if key in line and line.startswith("{"):
            event = json.loads(line)
            if event.get("request_id") == key:
                events.append(event["event"])
    assert events.count("created") == 1 and events.count("duplicate") == 1, events


if __name__ == "__main__":
    folder = ROOT / "evidence" / RUN
    folder.mkdir(parents=True)
    try:
        run()
        print("Đạt cả 6 ca.")
    finally:
        (folder / "results.json").write_text(json.dumps(REPORT, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
        try:
            output = compose("logs", "--no-color", "academic", "finance-api", "finance-worker",
                             capture=True)
            (folder / "events.log").write_text("\n".join(line for line in output.splitlines()
                                                         if RUN in line), encoding="utf-8")
        finally:
            compose("start", "rabbitmq", "finance-api", "finance-worker")
        print("Bằng chứng:", folder)
