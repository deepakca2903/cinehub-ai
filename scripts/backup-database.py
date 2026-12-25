"""Create a timestamped, plain SQL dump using the Compose MySQL container."""

from datetime import datetime
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
BACKUP_DIR = ROOT / "backups"


def main() -> int:
    BACKUP_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    destination = BACKUP_DIR / f"cinehub-{stamp}.sql"
    command = [
        "docker",
        "compose",
        "exec",
        "-T",
        "db",
        "sh",
        "-c",
        'exec mysqldump -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"',
    ]
    try:
        with destination.open("wb") as dump_file:
            subprocess.run(command, cwd=ROOT, stdout=dump_file, check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        destination.unlink(missing_ok=True)
        print(f"Database backup failed: {exc}")
        return 1

    print(f"Database backup saved to {destination.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
