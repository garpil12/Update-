import shutil
import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent / "data"
src = BASE_DIR / "antigcast_local.db"

if not src.exists():
    print("No sqlite db found at", src)
else:
    dst = Path(__file__).parent / "backups"
    dst.mkdir(exist_ok=True)

    ts = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    backup_path = dst / f"antigcast_local_backup_{ts}.db"

    shutil.copy2(src, backup_path)
    print("Backup created at:", backup_path)
