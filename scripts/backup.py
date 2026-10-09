#!/usr/bin/env python3
"""AEVRIX Automated Production Backup Script.

Creates compressed, timestamped backups of:
1. PostgreSQL Database (via pg_dump) or SQLite database.
2. Persistent Artifacts & Data Directory (uploads, vectors, generated documents).
3. SHA-256 Checksum generation for tamper detection.
4. Retention policy enforcement (pruning backups older than retention limit).
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

# Workspace root
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def get_sha256(filepath: Path) -> str:
    """Compute SHA-256 checksum of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def backup_sqlite(backup_dir: Path, timestamp: str) -> Path:
    """Safely back up SQLite database using sqlite3 vacuum/copy."""
    import sqlite3

    db_path = WORKSPACE_ROOT / "nova.db"
    if not db_path.exists():
        db_path = WORKSPACE_ROOT / "backend" / "nova.db"

    out_file = backup_dir / f"database_sqlite_{timestamp}.db"
    if db_path.exists():
        print(f"Backing up SQLite database from {db_path}...")
        con = sqlite3.connect(db_path)
        bck = sqlite3.connect(out_file)
        with bck:
            con.backup(bck)
        bck.close()
        con.close()
        print(f"SQLite backup created: {out_file} ({out_file.stat().st_size} bytes)")
    else:
        print("No local SQLite database found to back up.")
    return out_file


def backup_postgres(backup_dir: Path, timestamp: str, db_url: str) -> Path:
    """Back up PostgreSQL database using pg_dump."""
    out_file = backup_dir / f"database_postgres_{timestamp}.sql"
    print(f"Backing up PostgreSQL database to {out_file}...")
    try:
        cmd = ["pg_dump", "--dbname", db_url, "-F", "p", "-f", str(out_file)]
        subprocess.run(cmd, check=True)
        print(f"PostgreSQL backup created: {out_file} ({out_file.stat().st_size} bytes)")
    except Exception as e:
        print(f"PostgreSQL pg_dump encountered an error: {e}", file=sys.stderr)
        raise
    return out_file


def backup_artifacts(backup_dir: Path, timestamp: str) -> Path:
    """Archive data/ directory containing artifacts, memory, and uploads."""
    data_dir = WORKSPACE_ROOT / "data"
    out_archive = backup_dir / f"artifacts_{timestamp}.tar.gz"

    if data_dir.exists() and any(data_dir.iterdir()):
        print(f"Archiving persistent data from {data_dir}...")
        with tarfile.open(out_archive, "w:gz") as tar:
            tar.add(data_dir, arcname="data")
        print(f"Artifacts archive created: {out_archive} ({out_archive.stat().st_size} bytes)")
    else:
        print("Data directory is empty or does not exist. Creating empty placeholder archive.")
        with tarfile.open(out_archive, "w:gz") as tar:
            pass
    return out_archive


def enforce_retention(backup_dir: Path, max_backups: int = 7) -> None:
    """Keep only the most recent N backup sets."""
    bundles = sorted(backup_dir.glob("aevrix_backup_*.tar.gz"), key=lambda p: p.stat().st_mtime)
    if len(bundles) > max_backups:
        to_delete = bundles[:-max_backups]
        for b in to_delete:
            print(f"Pruning expired backup bundle: {b.name}")
            b.unlink(missing_ok=True)
            chk = b.with_suffix(b.suffix + ".sha256")
            chk.unlink(missing_ok=True)


def create_backup_bundle(output_dir: Path, max_retention: int = 7) -> Path:
    """Run full backup lifecycle and bundle into single verified archive."""
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    temp_dir = output_dir / f"temp_{timestamp}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    db_url = os.environ.get("DATABASE_URL", "")

    try:
        # 1. Back up database
        if "postgresql" in db_url:
            backup_postgres(temp_dir, timestamp, db_url)
        else:
            backup_sqlite(temp_dir, timestamp)

        # 2. Back up artifacts
        backup_artifacts(temp_dir, timestamp)

        # 3. Create consolidated bundle
        bundle_name = f"aevrix_backup_{timestamp}.tar.gz"
        bundle_path = output_dir / bundle_name
        print(f"Consolidating backup into bundle {bundle_path}...")
        with tarfile.open(bundle_path, "w:gz") as tar:
            for item in temp_dir.iterdir():
                tar.add(item, arcname=item.name)

        # 4. Generate Checksum
        checksum = get_sha256(bundle_path)
        chk_file = output_dir / f"{bundle_name}.sha256"
        chk_file.write_text(f"{checksum}  {bundle_name}\n")
        print(f"Checksum created: {chk_file} [{checksum[:16]}...]")

        # 5. Enforce retention policy
        enforce_retention(output_dir, max_retention)

        print(f"\nSUCCESS: Backup completed successfully: {bundle_path}")
        return bundle_path

    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AEVRIX Production Backup Tool")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=WORKSPACE_ROOT / "backups",
        help="Directory where backup bundles are stored",
    )
    parser.add_argument(
        "--retention",
        type=int,
        default=7,
        help="Number of backup bundles to retain",
    )
    args = parser.parse_args()

    try:
        create_backup_bundle(args.output_dir, args.retention)
        sys.exit(0)
    except Exception as exc:
        print(f"Backup failed: {exc}", file=sys.stderr)
        sys.exit(1)
