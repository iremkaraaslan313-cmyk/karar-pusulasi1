"""KARAR PUSULASI — tek komutla kurulum, hazırlık ve sunucu başlatma.

Kullanım:
    python run.py              # otomatik kurulum + hazırlık + sunucu + tarayıcı
    python run.py --no-browser # tarayıcıyı otomatik açma
    python run.py --port 8765  # farklı port
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import webbrowser
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

NODE_VERSION = "v22.14.0"
REQUIRED_PACKAGES = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("pydantic", "pydantic"),
    ("sklearn", "scikit-learn>=1.3"),
    ("pandas", "pandas>=2.0"),
    ("numpy", "numpy>=1.24"),
    ("joblib", "joblib>=1.3"),
    ("reportlab", "reportlab>=4.0"),
    ("pytest", "pytest>=7.4"),
    ("httpx", "httpx>=0.25"),
]


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def log(message: str) -> None:
    print(f"[KARAR PUSULASI] {message}", flush=True)


def check_python_dependencies() -> None:
    import importlib.util

    missing = [spec for module, spec in REQUIRED_PACKAGES if importlib.util.find_spec(module) is None]
    if not missing:
        log("Python bağımlılıkları hazır.")
        return
    log(f"Eksik Python paketleri kuruluyor: {', '.join(missing)}")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
        check=True,
        cwd=str(ROOT),
    )


def _node_archive_name() -> tuple[str, str]:
    system = sys.platform
    if system.startswith("win"):
        return f"node-{NODE_VERSION}-win-x64.zip", "zip"
    if system == "darwin":
        return f"node-{NODE_VERSION}-darwin-x64.tar.gz", "tar.gz"
    return f"node-{NODE_VERSION}-linux-x64.tar.xz", "tar.xz"


def ensure_node() -> tuple[Path, Path]:
    """Node.js ve npm-cli.js yolunu bulur; yoksa projeye yerel olarak indirir."""
    runtime = ROOT / ".runtime"
    archive_name, archive_kind = _node_archive_name()
    platform_suffix = "win-x64" if sys.platform.startswith("win") else "darwin-x64" if sys.platform == "darwin" else "linux-x64"
    folder = runtime / f"node-{NODE_VERSION}-{platform_suffix}"
    exe_name = "node.exe" if sys.platform.startswith("win") else "node"
    local_node = folder / exe_name
    local_npm = folder / "node_modules" / "npm" / "bin" / "npm-cli.js"

    if local_node.exists() and local_npm.exists():
        return local_node, local_npm

    system_node = shutil.which("node")
    if system_node and not sys.platform.startswith("win"):
        system_npm = shutil.which("npm")
        if system_npm:
            npm_cli = Path(system_npm).resolve().parent / ".." / "lib" / "node_modules" / "npm" / "bin" / "npm-cli.js"
            if npm_cli.exists():
                return Path(system_node), npm_cli

    runtime.mkdir(parents=True, exist_ok=True)
    archive = runtime / archive_name
    url = f"https://nodejs.org/dist/{NODE_VERSION}/{archive_name}"
    log(f"Yerel Node.js {NODE_VERSION} indiriliyor: {url}")
    urllib.request.urlretrieve(url, archive)
    if archive_kind == "zip":
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(runtime)
    else:
        mode = "r:xz" if archive_kind.endswith("xz") else "r:gz"
        with tarfile.open(archive, mode) as tf:
            tf.extractall(runtime)
    archive.unlink(missing_ok=True)
    if not (local_node.exists() and local_npm.exists()):
        raise RuntimeError("Node.js indirilemedi veya beklenen konuma açılmadı.")
    return local_node, local_npm


def run_npm(node: Path, npm_cli: Path, *args: str) -> None:
    env = os.environ.copy()
    env["PATH"] = str(node.parent) + os.pathsep + env.get("PATH", "")
    subprocess.run([str(node), str(npm_cli), *args], check=True, cwd=str(ROOT / "frontend"), env=env)


def ensure_frontend(node: Path, npm_cli: Path) -> None:
    frontend = ROOT / "frontend"
    dist_index = frontend / "dist" / "index.html"
    sources = list((frontend / "src").rglob("*.*"))
    newest_source = max((p.stat().st_mtime for p in sources), default=0.0)
    needs_install = not (frontend / "node_modules" / "react").exists()
    needs_build = not dist_index.exists() or (dist_index.stat().st_mtime < newest_source)

    if needs_install:
        log("Frontend paketleri kuruluyor (npm install)…")
        lock = frontend / "package-lock.json"
        run_npm(node, npm_cli, "ci" if lock.exists() else "install")
    else:
        log("Frontend paketleri hazır.")

    if needs_build:
        log("React arayüzü derleniyor (npm run build)…")
        run_npm(node, npm_cli, "run", "build")
    else:
        log("Frontend derlemesi güncel.")


def prepare_data_and_models() -> None:
    from backend.app import config
    from backend.app.database.db import init_db
    from backend.app.database.seed import seed_demo_if_empty
    from backend.app.ml.dataset import ensure_dataset
    from backend.app.ml.train import train_models

    log("Veri seti, modeller ve SQLite veritabanı kontrol ediliyor…")
    ensure_dataset(config.TRAINING_CSV_PATH, rows=config.SYNTHETIC_ROWS, seed=config.RANDOM_STATE)
    train_models(force=False)
    init_db()
    seed_demo_if_empty()
    log("Veri seti, iki Random Forest modeli ve demo kayıt hazır.")


def open_browser_later(url: str, delay: float = 1.5) -> None:
    def target() -> None:
        time.sleep(delay)
        webbrowser.open(url)

    threading.Thread(target=target, daemon=True).start()


def main() -> None:
    parser = argparse.ArgumentParser(description="KARAR PUSULASI tek komut başlatıcı")
    parser.add_argument("--no-browser", action="store_true", help="Tarayıcıyı otomatik açma")
    parser.add_argument("--port", type=int, default=None, help="Sunucu portu (varsayılan 8765)")
    args = parser.parse_args()

    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    if args.port is not None:
        os.environ["DECISION_COMPASS_PORT"] = str(args.port)

    from backend.app import config

    check_python_dependencies()
    node, npm_cli = ensure_node()
    ensure_frontend(node, npm_cli)
    prepare_data_and_models()

    import uvicorn

    log(f"Uygulama başlatılıyor: {config.APP_URL}")
    if not args.no_browser:
        open_browser_later(config.APP_URL)
    uvicorn.run("backend.app.main:app", host=config.HOST, port=config.PORT, reload=False, log_level="info")


if __name__ == "__main__":
    main()
