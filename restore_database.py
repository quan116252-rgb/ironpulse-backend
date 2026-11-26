
import os
import json
import base64
import sqlite3
import urllib.request

from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "db.sqlite3"
TEMP_DB = BASE_DIR / "db.restore.tmp"

GITHUB_API = "https://api.github.com"

BACKUP_REPO = os.environ.get(
    "GITHUB_BACKUP_REPO",
    "quan116252-rgb/ironpulse-database-backups"
)

GITHUB_BRANCH = os.environ.get(
    "GITHUB_BACKUP_BRANCH",
    "main"
)

# Chính xác 8 bảng nghiệp vụ của IronPulse
BUSINESS_TABLES = {
    "api_gymclass",
    "api_classregistration",
    "api_gympackage",
    "api_trainer",
    "api_checkinlog",
    "api_contactmessage",
    "api_memberpackage",
    "api_packagechangerequest",
}


def inspect_database(path):
    """
    Kiểm tra tính toàn vẹn và dữ liệu trong 8 bảng nghiệp vụ.
    Trả về: (database_valid, has_business_data)
    """

    if not path.exists() or path.stat().st_size == 0:
        return False, False

    connection = None

    try:
        connection = sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=15
        )

        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if not result or result[0] != "ok":
            return False, False

        tables = {
            row[0]
            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """).fetchall()
        }

        for table in BUSINESS_TABLES:
            if table not in tables:
                continue

            count = connection.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]

            if count > 0:
                return True, True

        return True, False

    except sqlite3.Error as error:
        print("SQLite inspection error:", error)
        return False, False

    finally:
        if connection:
            connection.close()


def github_request(url):
    token = os.environ.get("GITHUB_TOKEN")

    if not token:
        raise RuntimeError("Missing GITHUB_TOKEN")

    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "IronPulse-Database-Restore"
        }
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def get_latest_backup():
    url = (
        f"{GITHUB_API}/repos/{BACKUP_REPO}"
        f"/contents?ref={GITHUB_BRANCH}"
    )

    files = json.loads(github_request(url))

    backups = [
        item for item in files
        if item.get("type") == "file"
        and item.get("name", "").endswith(".sqlite3.enc")
    ]

    if not backups:
        raise RuntimeError("No encrypted backup found")

    return max(backups, key=lambda item: item["name"])


def download_backup(item):
    filename = item["name"]

    from urllib.parse import quote

    url = (
        f"{GITHUB_API}/repos/{BACKUP_REPO}"
        f"/contents/{quote(filename, safe='')}?ref={GITHUB_BRANCH}"
    )

    data = json.loads(github_request(url))

    if data.get("encoding") != "base64" or not data.get("content"):
        raise RuntimeError("Unsupported or empty backup response")

    return base64.b64decode(data["content"])


def restore_database():
    valid, has_data = inspect_database(DB_PATH)

    # Không bao giờ tự động ghi đè database có dữ liệu nghiệp vụ
    if valid and has_data:
        print("Existing database contains IronPulse business data.")
        print("Restore skipped to protect existing data.")
        return

    # Database bị lỗi nhưng vẫn còn dữ liệu: dừng để bảo vệ
    if DB_PATH.exists() and not valid and DB_PATH.stat().st_size > 0:
        raise RuntimeError(
            "Existing database is invalid. "
            "Automatic restore stopped for safety."
        )

    if valid:
        print("No business records found. Restore is required.")
    else:
        print("Database is missing. Restore is required.")

    key = os.environ.get("FERNET_KEY")

    if not key:
        raise RuntimeError("Missing FERNET_KEY")

    try:
        fernet = Fernet(key.encode("utf-8"))
    except Exception as error:
        raise RuntimeError("Invalid FERNET_KEY") from error

    print("Connecting to private GitHub backup repository...")

    backup = get_latest_backup()

    print("Downloading backup:", backup["name"])

    encrypted_data = download_backup(backup)

    try:
        decrypted_data = fernet.decrypt(encrypted_data)
    except InvalidToken as error:
        raise RuntimeError(
            "Backup decryption failed. Check FERNET_KEY."
        ) from error

    # Xóa file tạm cũ nếu còn tồn tại
    TEMP_DB.unlink(missing_ok=True)

    try:
        TEMP_DB.write_bytes(decrypted_data)

        backup_valid, backup_has_data = inspect_database(TEMP_DB)

        if not backup_valid or not backup_has_data:
            raise RuntimeError(
                "Backup is invalid or contains no business records."
            )

        # Kiểm tra lại database hiện tại trước khi thay thế
        current_valid, current_has_data = inspect_database(DB_PATH)

        if current_valid and current_has_data:
            raise RuntimeError(
                "Database now contains business data. Restore cancelled."
            )

        if (
            DB_PATH.exists()
            and not current_valid
            and DB_PATH.stat().st_size > 0
        ):
            raise RuntimeError(
                "Database became invalid. Restore cancelled."
            )

        # Chỉ thực hiện khi ứng dụng chưa khởi động.
        # Xóa các SQLite sidecar của database trống trước khi thay thế.
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(DB_PATH) + suffix)
            sidecar.unlink(missing_ok=True)

        # TEMP_DB cùng thư mục để thay thế nguyên tử
        os.replace(TEMP_DB, DB_PATH)

        print("DATABASE RESTORE SUCCESS")
        print("Restored backup:", backup["name"])
        print("Database:", DB_PATH)

    finally:
        TEMP_DB.unlink(missing_ok=True)


if __name__ == "__main__":
    restore_database()
