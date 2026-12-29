"""Runs the app on this computer (Windows, Linux or macOS).

    python scripts/dev.py start     set up whatever is missing, then run the app
    python scripts/dev.py stop      stop a running app from another terminal
    python scripts/dev.py setup     install, download models, create the database, migrate, seed, build
    python scripts/dev.py seed      delete all data and load the demo data again
    python scripts/dev.py clear     delete all data except the demo account
    python scripts/dev.py user      add a clinician account: user EMAIL "FULL NAME"
    python scripts/dev.py db        show the PostgreSQL tables; `db children` shows the newest rows
    python scripts/dev.py train     generate the training data and train the classifier
    python scripts/dev.py test      run the backend tests (arguments go to pytest)
    python scripts/dev.py e2e       run the browser tests against the running app

`start --dev` reloads the backend and the frontend while you change code.
Only the standard library is imported here, so any Python 3.12+ can run this file.
"""

import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / ".local"
LOGS = LOCAL / "logs"
PGDATA = LOCAL / "pgdata"
STOP_FILE = LOCAL / "stop"
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
WINDOWS = os.name == "nt"
VENV_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
DATABASE = "digital_behaviour"
DEV_PORT = 5173


class DevError(Exception):
    pass


def say(message: str) -> None:
    print(f"> {message}", flush=True)


def run(*command: object, **kwargs) -> None:
    result = subprocess.run([str(c) for c in command], **kwargs)
    if result.returncode:
        shown = " ".join(str(c) for c in command)
        raise DevError(f"Command failed ({result.returncode}): {shown}")


# --- configuration ---


def load_env() -> dict[str, str]:
    path = ROOT / ".env"
    if not path.exists():
        text = (ROOT / ".env.example").read_text(encoding="utf-8")
        text = re.sub(r"(?m)(?<==)change-me$", lambda _: secrets.token_urlsafe(36), text)
        path.write_text(text, encoding="utf-8")
        say("Created .env with random secrets")
    env = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    if "JWT_SECRET" not in env:
        raise DevError(".env is from an older version. Delete it, and a new one is created on the next start.")
    return env


def app_env(env: dict[str, str], *, test: bool = False) -> dict[str, str]:
    name = DATABASE + ("_test" if test else "")
    url = f"postgresql+psycopg://{DATABASE}:{env['DB_PASSWORD']}@127.0.0.1:{env['POSTGRES_PORT']}/{name}"
    return {**os.environ, **env, "DATABASE_URL": url, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}


# --- PostgreSQL ---


def pg_bin() -> Path:
    if folder := os.environ.get("PG_BIN"):
        return Path(folder)
    base = (
        Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "PostgreSQL"
        if WINDOWS
        else Path("/usr/lib/postgresql")
    )
    # An existing cluster can only be opened by the major version that created it.
    pinned = (PGDATA / "PG_VERSION").read_text().strip() if (PGDATA / "PG_VERSION").exists() else ""
    candidates = []
    if base.exists():
        versions = [d for d in base.iterdir() if d.name.isdigit() and int(d.name) >= 14]
        versions.sort(key=lambda d: (d.name != pinned, int(d.name)))
        candidates += [d / "bin" for d in versions]
    if found := shutil.which("pg_ctl"):
        candidates.append(Path(found).parent)
    for folder in candidates:
        if (folder / f"initdb{'.exe' if WINDOWS else ''}").exists():
            return folder
    raise DevError("PostgreSQL was not found. Install version 14 or newer, or set PG_BIN to the folder with initdb.")


def uses_system_postgres(env: dict[str, str]) -> bool:
    return env.get("USE_SYSTEM_POSTGRES", "false").lower() == "true"


def pg_running() -> bool:
    if not (PGDATA / "PG_VERSION").exists():
        return False
    status = subprocess.run([str(pg_bin() / "pg_ctl"), "-D", str(PGDATA), "status"], stdout=subprocess.DEVNULL)
    return status.returncode == 0


def pg_start(env: dict[str, str]) -> bool:
    """Returns True if this call started the server."""
    if uses_system_postgres(env):
        return False
    LOGS.mkdir(parents=True, exist_ok=True)
    if not (PGDATA / "PG_VERSION").exists():
        say("Creating a private PostgreSQL server in .local/pgdata")
        password_file = LOCAL / "pw"
        password_file.write_text(env["POSTGRES_ADMIN_PASSWORD"], encoding="utf-8")
        try:
            run(
                pg_bin() / "initdb", "-D", PGDATA, "-U", "postgres", "-E", "UTF8", "--locale=C",
                "-A", "scram-sha-256", f"--pwfile={password_file}", stdout=subprocess.DEVNULL,
            )  # fmt: skip
        finally:
            password_file.unlink(missing_ok=True)
    if pg_running():
        return False
    say(f"Starting PostgreSQL on port {env['POSTGRES_PORT']}")
    options = f"-p {env['POSTGRES_PORT']} -c listen_addresses=127.0.0.1 -c max_connections=40"
    if not WINDOWS:
        options += f" -k {LOCAL}"
    # Output goes to a file, never a pipe: the server would keep a pipe open and block us.
    run(
        pg_bin() / "pg_ctl", "-D", PGDATA, "-l", LOGS / "postgres.log", "-o", options, "-w", "start",
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )  # fmt: skip
    return True


def pg_stop(env: dict[str, str]) -> None:
    if not uses_system_postgres(env) and pg_running():
        subprocess.run(
            [str(pg_bin() / "pg_ctl"), "-D", str(PGDATA), "-m", "fast", "-w", "stop"], stdout=subprocess.DEVNULL
        )


def script(env: dict[str, str], name: str, *args: str, test: bool = False) -> None:
    run(VENV_PYTHON, ROOT / "scripts" / name, *args, env=app_env(env, test=test))


# --- setup steps ---


def install_python() -> None:
    lock = "".join((BACKEND / f).read_text() for f in ("requirements.txt", "requirements-dev.txt"))
    stamp = ROOT / ".venv" / ".installed"
    if VENV_PYTHON.exists() and stamp.exists() and stamp.read_text() == lock:
        return
    say("Installing Python packages")
    if not VENV_PYTHON.exists():
        run(sys.executable, "-m", "venv", ROOT / ".venv")
    run(
        VENV_PYTHON, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", BACKEND / "requirements-dev.txt"
    )
    stamp.write_text(lock)


def node() -> str:
    if path := shutil.which("node"):
        return path
    raise DevError("Node.js was not found. Install version 22 or newer from nodejs.org.")


def install_node() -> None:
    node()
    lock = (FRONTEND / "package-lock.json").read_text(encoding="utf-8")
    stamp = FRONTEND / "node_modules" / ".installed"
    if stamp.exists() and stamp.read_text(encoding="utf-8") == lock:
        return
    say("Installing frontend packages")
    run(shutil.which("npm"), "ci", "--no-audit", "--no-fund", "--loglevel=error", cwd=FRONTEND)
    stamp.write_text(lock, encoding="utf-8")


def build_frontend() -> None:
    marker = FRONTEND / "dist" / "index.html"
    sources = [p for folder in ("src", "public") for p in (FRONTEND / folder).rglob("*") if p.is_file()]
    sources += [FRONTEND / name for name in ("index.html", "package.json", "vite.config.ts")]
    if marker.exists() and marker.stat().st_mtime > max(p.stat().st_mtime for p in sources):
        return
    say("Building the frontend")
    run(shutil.which("npm"), "run", "build", "--silent", cwd=FRONTEND)


def setup(env: dict[str, str], *, build: bool = True) -> bool:
    install_python()
    install_node()
    script(env, "download_models.py")
    started = pg_start(env)
    script(env, "create_database.py")
    run(VENV_PYTHON, "-m", "alembic", "upgrade", "head", cwd=BACKEND, env=app_env(env))
    script(env, "seed.py")
    if build:
        build_frontend()
    return started


# --- running ---


def fetch(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            return json.loads(response.read() or b"{}")
    except (urllib.error.URLError, OSError, ValueError):
        return None


def port_in_use(port: int) -> bool:
    import socket

    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def start(env: dict[str, str], *, dev: bool) -> None:
    port = int(env.get("WEB_PORT", "8010"))
    for used in [port, *([DEV_PORT] if dev else [])]:
        if port_in_use(used):
            raise DevError(f"Port {used} is in use. Is the app already running? WEB_PORT in .env changes the port.")
    STOP_FILE.unlink(missing_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    processes: dict[str, subprocess.Popen] = {}
    logs = []

    def launch(name: str, command: list, cwd: Path) -> None:
        log = open(LOGS / f"{name}.log", "w", encoding="utf-8")  # noqa: SIM115
        logs.append(log)
        processes[name] = subprocess.Popen(
            [str(c) for c in command], cwd=cwd, env=app_env(env), stdout=log, stderr=subprocess.STDOUT
        )

    try:
        setup(env, build=not dev)
        launch(
            "app",
            [VENV_PYTHON, "-m", "uvicorn", "app.main:app", "--port", port, *(["--reload"] if dev else [])],
            BACKEND,
        )
        if dev:
            launch("vite", [node(), "node_modules/vite/bin/vite.js", "--port", DEV_PORT, "--strictPort"], FRONTEND)
        say("Loading the models")
        deadline = time.monotonic() + 180
        while True:
            for name, process in processes.items():
                if process.poll() is not None:
                    raise DevError(f"{name} stopped. See .local/logs/{name}.log")
            health = fetch(f"http://127.0.0.1:{port}/api/health")
            if health and health["models"] == "ready":
                break
            if (health and health["models"] == "failed") or time.monotonic() > deadline:
                raise DevError("The app did not become ready. See .local/logs/app.log")
            time.sleep(0.5)
        print(
            f"\n  The app is running\n\n"
            f"    Open       http://localhost:{DEV_PORT if dev else port}\n"
            f"    Sign in    doctor@clinic.example / {env.get('DEMO_PASSWORD')}\n"
            f"    API docs   http://localhost:{port}/api/docs\n"
            f"    Logs       .local/logs/\n\n  Press Ctrl+C to stop.\n",
            flush=True,
        )
        while not STOP_FILE.exists():
            for name, process in processes.items():
                if process.poll() is not None:
                    raise DevError(f"{name} stopped unexpectedly. See .local/logs/{name}.log")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        # A second Ctrl+C must not interrupt the clean shutdown of the database.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        say("Stopping")
        for process in processes.values():
            if process.poll() is None:
                if WINDOWS:  # also ends the worker of --reload
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
                else:
                    process.terminate()
        for process in processes.values():
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
        for log in logs:
            log.close()
        pg_stop(env)
        STOP_FILE.unlink(missing_ok=True)


def main() -> None:
    if sys.version_info < (3, 12):
        raise DevError("Python 3.12 or newer is required.")
    command, rest = (sys.argv[1:] or ["help"])[0], sys.argv[2:]
    if command == "stop":
        LOCAL.mkdir(exist_ok=True)
        STOP_FILE.touch()
        say("Asked the app to stop")
        return
    if command not in ("start", "setup", "seed", "clear", "user", "db", "train", "test", "e2e"):
        print(__doc__)
        return
    LOCAL.mkdir(exist_ok=True)
    env = load_env()
    if command == "start":
        start(env, dev="--dev" in rest)
    elif command == "setup":
        if setup(env):
            pg_stop(env)
        say("Ready. Run: python scripts/dev.py start")
    elif command == "train":
        install_python()
        script(env, "download_models.py")
        run(VENV_PYTHON, ROOT / "ml" / "generate_dataset.py", env=app_env(env))
        run(VENV_PYTHON, ROOT / "ml" / "train.py", *rest, env=app_env(env))
    elif command == "e2e":
        base = f"http://localhost:{env.get('WEB_PORT', '8010')}"
        if not fetch(f"{base}/api/health"):
            raise DevError("Start the app first: python scripts/dev.py start")
        run(
            node(), "node_modules/@playwright/test/cli.js", "test", *rest,
            cwd=FRONTEND, env={**app_env(env), "BASE_URL": base},
        )  # fmt: skip
    else:
        install_python()
        started = pg_start(env)
        try:
            if command == "test":
                script(env, "create_database.py", test=True)
                run(VENV_PYTHON, "-m", "pytest", *rest, cwd=BACKEND, env=app_env(env, test=True))
            else:
                names = {"seed": ("seed.py", "--reset"), "clear": ("seed.py", "--empty"), "user": ("add_user.py",)}
                script(env, *names.get(command, ("show_tables.py",)), *rest)
        finally:
            if started:
                pg_stop(env)


if __name__ == "__main__":
    try:
        main()
    except DevError as error:
        print(f"\n{error}", file=sys.stderr)
        sys.exit(1)
