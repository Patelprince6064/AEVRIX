#!/usr/bin/env python3
"""AEVRIX Automated Production Restore Script.

Restores application state from a verified backup bundle:
1. Validates archive integrity with SHA-256 checksum.
2. Extracts artifacts and persistent data directories.
3. Restores SQLite database or PostgreSQL database via psql.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def verify_checksum(bundle_path: Path) -> bool:
    """Verify SHA-256 checksum if .sha256 file exists."""
    chk_file = bundle_path.with_suffix(bundle_path.suffix + ".sha256")
    if not chk_file.exists():
        print("Warning: No .sha256 checksum file found. Skipping checksum verification.")
        return True

    expected = chk_file.read_text().split()[0].strip()
    h = hashlib.sha256()
    with open(bundle_path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    actual = h.hexdigest()

    if actual != expected:
        print(f"ERROR: Checksum mismatch! Expected {expected}, got {actual}", file=sys.stderr)
        return False
    print(f"Checksum verified: {actual[:16]}... [OK]")
    return True


def restore_backup_bundle(bundle_path: Path, target_data_dir: Path = None) -> None:
    """Extract bundle and restore components."""
    if not bundle_path.exists():
        raise FileNotFoundError(f"Backup file not found: {bundle_path}")

    if not verify_checksum(bundle_path):
        raise ValueError("Archive integrity check failed. Restore aborted.")

    extract_tmp = bundle_path.parent / f"restore_tmp_{bundle_path.stem}"
    extract_tmp.mkdir(parents=True, exist_ok=True)

    try:
        print(f"Extracting bundle {bundle_path.name}...")
        with tarfile.open(bundle_path, "r:gz") as tar:
            tar.extractall(path=extract_tmp)

        # 1. Restore artifacts
        artifact_archives = list(extract_tmp.glob("artifacts_*.tar.gz"))
        if artifact_archives:
            dest_data = target_data_dir or (WORKSPACE_ROOT / "data")
            dest_data.mkdir(parents=True, exist_ok=True)
            print(f"Restoring artifacts to {dest_data}...")
            with tarfile.open(artifact_archives[0], "r:gz") as tar:
                tar.extractall(path=dest_data.parent)
            print("Artifacts restored successfully.")

        # 2. Restore Database
        sqlite_backups = list(extract_tmp.glob("database_sqlite_*.db"))
        postgres_backups = list(extract_tmp.glob("database_postgres_*.sql"))

        if postgres_backups:
            db_url = os.environ.get("DATABASE_URL")
            if not db_url:
                print(f"Found PostgreSQL backup {postgres_backups[0].name}, but DATABASE_URL is not set.")
                print(f"To restore manually run: psql <DATABASE_URL> -f {postgres_backups[0]}")
            else:
                print(f"Restoring PostgreSQL database from {postgres_backups[0].name}...")
                subprocess.run(["psql", "--dbname", db_url, "-f", str(postgres_backups[0])], check=True)
                print("PostgreSQL database restored.")

        elif sqlite_backups:
            dest_db = WORKSPACE_ROOT / "nova.db"
            print(f"Restoring SQLite database to {dest_db}...")
            shutil.copy2(sqlite_backups[0], dest_db)
            print("SQLite database restored.")

        print(f"\nSUCCESS: Restoration completed successfully from {bundle_path.name}.")

    finally:
        if extract_tmp.exists():
            shutil.rmtree(extract_tmp, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AEVRIX Production Restore Tool")
    parser.add_argument("bundle", type=Path, help="Path to aevrix_backup_*.tar.gz file")
    args = parser.parse_args()

    try:
        restore_backup_bundle(args.bundle)
        sys.exit(0)
    except Exception as exc:
        print(f"Restore failed: {exc}", file=sys.stderr)
        sys.exit(1)
