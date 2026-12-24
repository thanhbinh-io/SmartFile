import logging
import time
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


# 1. Xác định đường dẫn dự án
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_ROOT / "experiments" / "logs"
LOG_FILE = LOG_DIR / "activity.log"


# 2. Danh sách thư mục bỏ qua
IGNORE_DIRS = {
    ".venv",
    ".git",
    "__pycache__",
    ".ipynb_checkpoints",
    "logs",
    ".vscode"
}


# 4. Xử lý sự kiện
class ActivityHandler(FileSystemEventHandler):

    def on_any_event(self, event):
        if event.event_type not in {
            "created", "modified", "deleted", "moved"
        }:
            return

        path = Path(event.src_path).relative_to(PROJECT_ROOT)

        if any(part.lower() in IGNORE_DIRS for part in path.parts):
            return

        item_type = "FOLDER" if event.is_directory else "FILE"
        action = event.event_type.upper()

        if event.event_type == "moved":
            destination = Path(event.dest_path).relative_to(PROJECT_ROOT)

            if any(part.lower() in IGNORE_DIRS
                   for part in destination.parts):
                return

            logging.info(
                f"{action} | {item_type} | {path} -> {destination}"
            )
        else:
            logging.info(f"{action} | {item_type} | {path}")


# 5. Khởi chạy chương trình
def main():
    import argparse
    import sys
    # Trên Windows, stdout chuyển hướng có thể dùng CP1252.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    argparse.ArgumentParser(description="Ghi nhật ký thay đổi trong dự án SmartFile.").parse_args()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    # 3. Cấu hình ghi nhật ký
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
    observer = Observer()
    handler = ActivityHandler()

    observer.schedule(
        handler,
        str(PROJECT_ROOT),
        recursive=True
    )

    observer.start()
    logging.info("SmartFile Watchdog STARTED")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logging.info("SmartFile Watchdog STOPPED")

    finally:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
