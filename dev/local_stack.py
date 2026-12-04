"""Chạy hệ thống KHÔNG cần Docker (chỉ dùng trên Linux có rabbitmq-server cài sẵn).

Chỉ phục vụ kiểm thử khi không có Docker. Trên máy nhóm hãy dùng docker compose.
  python3 dev/local_stack.py up | down | status
  python3 dev/local_stack.py stop|start|kill <service...>
  python3 dev/local_stack.py logs <service>
"""
import os
import signal
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STATE = os.path.join(ROOT, ".local")
LOGS = os.path.join(ROOT, "logs")
PY = sys.executable

ENV = {
    "DB_PATH": os.path.join(STATE, "finance.db"),
    "LOG_DIR": LOGS,
    "FINANCE_URL": "http://127.0.0.1:8001",
    "FINANCE_TIMEOUT": "3",
    "RABBITMQ_URL": "amqp://tuition_demo:local_demo_only@127.0.0.1:5672/%2F",
    "QUEUE_NAME": "tuition.create",
    "TZ_OFFSET_HOURS": "7",
}
APPS = {
    "academic": [PY, "-m", "uvicorn", "app.academic:app", "--host", "127.0.0.1", "--port", "8000"],
    "finance-api": [PY, "-m", "uvicorn", "app.finance:app", "--host", "127.0.0.1", "--port", "8001"],
    "finance-worker": [PY, "-m", "app.worker"],
}
HEALTH = {"academic": "http://127.0.0.1:8000/health", "finance-api": "http://127.0.0.1:8001/health"}


def _pid(name):
    try:
        with open(os.path.join(STATE, f"{name}.pid")) as f:
            pid = int(f.read())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


def _wait_http(url, timeout=20):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.time() + timeout
    while time.time() < end:
        try:
            opener.open(url, timeout=1)
            return True
        except Exception:
            time.sleep(0.3)
    return False


def start(name):
    if name == "rabbitmq":
        subprocess.run(["sudo", "rabbitmq-server", "-detached"], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["sudo", "rabbitmqctl", "await_startup", "--timeout", "60"], check=False,
                       stdout=subprocess.DEVNULL)
        _wait_http("http://127.0.0.1:15672/", 30)
        return
    if _pid(name):
        return
    os.makedirs(STATE, exist_ok=True)
    env = {**os.environ, **ENV, "SERVICE_NAME": name}
    out = open(os.path.join(STATE, f"{name}.out"), "a")
    p = subprocess.Popen(APPS[name], cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT,
                         start_new_session=True)
    with open(os.path.join(STATE, f"{name}.pid"), "w") as f:
        f.write(str(p.pid))
    if name in HEALTH:
        _wait_http(HEALTH[name])
    else:
        time.sleep(1.5)


def stop(name, sig=signal.SIGTERM):
    if name == "rabbitmq":
        subprocess.run(["sudo", "rabbitmqctl", "stop"], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    pid = _pid(name)
    if not pid:
        return
    os.killpg(pid, sig)
    for _ in range(50):
        if not _pid(name):
            break
        time.sleep(0.1)
    try:
        os.remove(os.path.join(STATE, f"{name}.pid"))
    except OSError:
        pass


def main(argv):
    cmd, names = argv[0], argv[1:]
    if cmd == "up":
        for n in ["rabbitmq", "finance-api", "finance-worker", "academic"]:
            start(n)
    elif cmd == "down":
        for n in APPS:
            stop(n)
    elif cmd == "start":
        for n in names:
            start(n)
    elif cmd == "stop":
        for n in names:
            stop(n)
    elif cmd == "kill":
        for n in names:
            stop(n, signal.SIGKILL)
    elif cmd == "restart-worker":
        # Tương đương "docker compose up -d --force-recreate finance-worker":
        # khởi động lại worker với biến môi trường hiện tại (ví dụ ACK_DELAY_SECONDS).
        stop("finance-worker", signal.SIGKILL)
        start("finance-worker")
    elif cmd == "restart":
        for n in names:
            stop(n, signal.SIGKILL)
            start(n)
    elif cmd == "status":
        for n in APPS:
            print(n, "running" if _pid(n) else "stopped")
    elif cmd == "logs":
        path = os.path.join(LOGS, f"{names[0]}.log")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                sys.stdout.write(f.read())
    else:
        sys.exit(f"Lệnh không hợp lệ: {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
