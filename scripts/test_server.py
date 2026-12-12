"""Create a disposable database and media directory for browser tests."""

from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, sys, os

root = Path(__file__).resolve().parents[1]
runtime = root / ".runtime"
runtime.mkdir(exist_ok=True)
with TemporaryDirectory(dir=runtime, ignore_cleanup_errors=True) as tmp:
    env = {
        **os.environ,
        "SQLITE_PATH": str(Path(tmp) / "test.sqlite3"),
        "MEDIA_ROOT": str(Path(tmp) / "media"),
        "CAMPUSFIX_MODE": "demo", "CAMPUSFIX_BROWSER_TEST": "1",
        "TRUSTED_ORIGINS": "http://127.0.0.1:5174",
        "DJANGO_SECRET_KEY": "ephemeral-browser-test-database-only",
    }
    env.pop("POSTGRES_HOST", None)
    python = (
        root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    for args in [
        ["migrate"],
        ["seed_demo"],
        ["runserver", "127.0.0.1:8011", "--noreload", "--insecure"],
    ]:
        subprocess.run(
            [python, "manage.py", *args], cwd=root / "backend", env=env, check=True
        )

