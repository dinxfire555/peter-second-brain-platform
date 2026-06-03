import os
import shutil
import time
import logging
from pathlib import Path

MAX_RENAME_RETRIES = 3

def backup_file(source: Path, dest: Path) -> bool:
    """
    Copy source -> dest safely with retries, returns False if fails (non-fatal).
    """
    if not source.exists():
        return False
    # Ensure destination directory exists
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(MAX_RENAME_RETRIES):
        try:
            shutil.copy2(str(source), str(dest))
            return True
        except OSError as e:
            wait = 0.5 * (2 ** attempt)
            if attempt < MAX_RENAME_RETRIES - 1:
                time.sleep(wait)
            else:
                logging.warning(f"⚠️  backup_file: Failed to backup {source} to {dest} ({e})")
    return False

def atomic_write(target: Path, content: str) -> bool:
    """
    Ghi file an toàn theo 4 giai đoạn:
      1. Write content → .tmp   (nếu fail ở đây: không có gì thay đổi)
      2. Backup target → .bak   (nếu target tồn tại)
      3. Rename .tmp → target   (retry với exponential backoff)
      4. Copy+Delete fallback   (nếu rename exhausted — sync lock scenario)
    Nếu tất cả fail → rollback từ .bak + exit 1.

    Port từ Move-WithRetry + Copy+Delete pattern của sync_mcp.ps1 v4.0.
    Cross-platform: os.replace() dùng MoveFileEx trên Windows.
    """
    tmp = target.with_suffix(target.suffix + ".tmp")
    bak = target.with_suffix(target.suffix + ".bak")

    # Ensure parent directory exists
    target.parent.mkdir(parents=True, exist_ok=True)

    # ── Giai đoạn 1: Write to tmp ───────────────────────────────────
    try:
        tmp.write_text(content, encoding="utf-8")
    except OSError as e:
        logging.error(f"❌ Cannot write to tmp file {tmp}: {e}")
        return False

    # ── Giai đoạn 2: Backup existing target ─────────────────────────
    if target.exists():
        try:
            shutil.copy2(str(target), str(bak))
        except OSError as e:
            logging.warning(f"⚠️  Backup failed (non-fatal): {e}")
            bak = None  # Tiếp tục không có backup

    # ── Giai đoạn 3: Rename với exponential backoff ──────────────────
    for attempt in range(MAX_RENAME_RETRIES):
        try:
            os.replace(str(tmp), str(target))  # Tường minh: os.replace, không Path.replace
            # Thành công — cleanup
            if bak and bak.exists():
                bak.unlink(missing_ok=True)
            logging.info(f"✅ atomic_write: rename succeeded (attempt {attempt + 1})")
            return True
        except OSError as e:
            wait = 0.5 * (2 ** attempt)  # exponential: 0.5s, 1.0s, 2.0s
            if attempt < MAX_RENAME_RETRIES - 1:
                logging.warning(f"⚠️  Rename attempt {attempt + 1} failed ({e}). Retrying in {wait:.1f}s...")
                time.sleep(wait)
            else:
                logging.warning(f"⚠️  Rename failed after {MAX_RENAME_RETRIES} attempts. Trying copy+delete fallback...")

    # ── Giai đoạn 4: Copy+Delete fallback (sync lock scenario) ───
    try:
        shutil.copy2(str(tmp), str(target))  # copy không cần rename — bypass file lock
        tmp.unlink(missing_ok=True)
        if bak and bak.exists():
            bak.unlink(missing_ok=True)
        logging.info("✅ atomic_write: copy+delete fallback succeeded.")
        return True
    except OSError as e:
        logging.error(f"❌ CRITICAL: copy+delete fallback also failed: {e}")

    # ── Rollback ─────────────────────────────────────────────────────
    tmp.unlink(missing_ok=True)  # Dọn tmp
    if bak and bak.exists():
        try:
            shutil.copy2(str(bak), str(target))
            logging.info("↩️  Rollback successful: restored from .bak")
        except OSError as re:
            logging.error(f"❌ Rollback also failed. Backup preserved at: {bak}")
            logging.error(f"   Manual recovery: copy '{bak}' to '{target}'")
    return False
