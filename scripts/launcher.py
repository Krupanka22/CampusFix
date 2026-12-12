"""Configure and launch a local CampusFix installation without manual database setup."""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
WIN = os.name == "nt"
VENV = ROOT / ".venv" / ("Scripts/python.exe" if WIN else "bin/python")
FRONT = ROOT / "frontend"
RUNTIME = ROOT / ".runtime"
STATE = RUNTIME / "services.json"
CONNECTION = RUNTIME / "connection.json"
READY = RUNTIME / "ready"
INSTALL_STAMP = RUNTIME / "dependencies.sha256"
BUILD_STAMP = RUNTIME / "frontend-build.sha256"
RUNTIME.mkdir(exist_ok=True)
os.environ.setdefault("npm_config_cache", str(RUNTIME / "npm-cache"))


def run(*args, cwd=ROOT):
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)


def fingerprint(paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def dependency_hash():
    return fingerprint([ROOT / "backend/requirements.txt", FRONT / "package-lock.json"])


def build():
    paths = [
        *list((FRONT / "src").rglob("*")),
        FRONT / "index.html",
        FRONT / "package-lock.json",
        FRONT / "vite.config.js",
        FRONT / "tailwind.config.cjs",
    ]
    digest = fingerprint([p for p in paths if p.is_file()])
    if (
        not (FRONT / "dist/index.html").exists()
        or not BUILD_STAMP.exists()
        or BUILD_STAMP.read_text() != digest
    ):
        run(shutil.which("npm.cmd" if WIN else "npm"), "run", "build", cwd=FRONT)
        BUILD_STAMP.write_text(digest)


def prepare_database():
    run(VENV, "scripts/configure.py")
    for command in ["migrate", "seed_demo", "check"]:
        run(VENV, "backend/manage.py", command)


def setup():
    if sys.version_info < (3, 10):
        sys.exit("Install Python 3.10 or newer from python.org.")
    npm = shutil.which("npm.cmd" if WIN else "npm")
    if not npm or not shutil.which("node"):
        sys.exit("Install Node.js 22 LTS or newer and reopen the launcher.")
    if not VENV.exists():
        run(sys.executable, "-m", "venv", ROOT / ".venv")
    run(VENV, "-m", "pip", "install", "-r", "backend/requirements.txt")
    run(npm, "ci", "--include=dev", cwd=FRONT)
    prepare_database()
    build()
    INSTALL_STAMP.write_text(dependency_hash())
    READY.touch()
    print("Setup complete. Run start.bat or ./start.sh.")


def stop():
    if not STATE.exists():
        return
    import psutil

    for pid, born in json.loads(STATE.read_text()):
        try:
            proc = psutil.Process(pid)
            if proc.create_time() != born:
                continue
            children = proc.children(recursive=True)
            for child in children:
                child.terminate()
            proc.terminate()
            _, remaining = psutil.wait_procs([proc, *children], timeout=4)
            for child in remaining:
                child.kill()
        except psutil.NoSuchProcess:
            pass
    STATE.unlink(missing_ok=True)
    CONNECTION.unlink(missing_ok=True)


def free_port(preferred):
    for port in range(preferred, preferred + 100):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No available port near {preferred}.")


def healthy(url):
    try:
        with urllib.request.urlopen(url + "/api/health/", timeout=2) as response:
            return json.load(response).get("service") == "campusfix"
    except (OSError, ValueError):
        return False


def show(url):
    print(
        f"CampusFix: {url}\nDemo: student, admin, staff or hod @campusfix.demo | CampusFix@123\nStop with stop.bat or ./stop.sh.",
        flush=True,
    )
    if os.getenv("CAMPUSFIX_NO_BROWSER") != "1":
        webbrowser.open(url)


def start():
    if (
        not READY.exists()
        or not VENV.exists()
        or not (FRONT / "node_modules/vite").exists()
        or not INSTALL_STAMP.exists()
        or INSTALL_STAMP.read_text() != dependency_hash()
    ):
        setup()
    if Path(sys.executable).resolve() != VENV.resolve():
        return run(VENV, __file__, "start")
    import psutil

    if STATE.exists() and CONNECTION.exists():
        state = json.loads(STATE.read_text())
        url = json.loads(CONNECTION.read_text())["frontend"]
        if (
            len(state) == 3
            and all(
                psutil.pid_exists(pid) and psutil.Process(pid).create_time() == born
                for pid, born in state
            )
            and healthy(url)
        ):
            return show(url)
    stop()
    prepare_database()
    build()
    backend_port = free_port(int(os.getenv("BACKEND_PORT", "8000")))
    frontend_port = free_port(int(os.getenv("FRONTEND_PORT", "5173")))
    url = f"http://127.0.0.1:{frontend_port}"
    backend = f"http://127.0.0.1:{backend_port}"
    env = {
        **os.environ,
        "BACKEND_URL": backend,
        "TRUSTED_ORIGINS": f"{url},http://localhost:{frontend_port}",
        "CORS_ALLOWED_ORIGINS": f"{url},http://localhost:{frontend_port}",
    }
    jobs = []
    try:
        for name, args, cwd in [
            (
                "backend",
                [
                    VENV,
                    "manage.py",
                    "runserver",
                    f"127.0.0.1:{backend_port}",
                    "--noreload",
                    "--insecure",
                ],
                ROOT / "backend",
            ),
            (
                "frontend",
                [
                    shutil.which("node"),
                    "node_modules/vite/bin/vite.js",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(frontend_port),
                ],
                FRONT,
            ),
            (
                "sla-monitor",
                [VENV, "manage.py", "process_deadlines", "--watch", "--interval", "60"],
                ROOT / "backend",
            ),
        ]:
            with (RUNTIME / (name + ".log")).open("ab") as log:
                proc = subprocess.Popen(
                    list(map(str, args)),
                    cwd=cwd,
                    env=env,
                    stdout=log,
                    stderr=log,
                    creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0,
                )
            jobs.append([proc.pid, psutil.Process(proc.pid).create_time()])
            STATE.write_text(json.dumps(jobs))
        for target in [backend, url]:
            for attempt in range(60):
                if healthy(target):
                    break
                if any(not psutil.pid_exists(pid) for pid, _ in jobs):
                    raise RuntimeError(
                        "A CampusFix service stopped. See .runtime logs."
                    )
                time.sleep(0.5)
            else:
                raise RuntimeError("Startup failed. See .runtime logs.")
        CONNECTION.write_text(
            json.dumps({"frontend": url, "backend": backend}, indent=2)
        )
        show(url)
    except BaseException:
        stop()
        raise


if __name__ == "__main__":
    try:
        {"start": start, "setup": setup, "stop": stop}[sys.argv[1]]()
    except (subprocess.CalledProcessError, RuntimeError) as error:
        sys.exit(f"CampusFix could not start: {error}")
