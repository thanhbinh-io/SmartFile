"""Khởi động giao diện từ mã nguồn SmartFile."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

if __name__ == "__main__":
    try:
        from smartfile.gui.app import main
    except ModuleNotFoundError as exc:
        if exc.name not in ("tkinter", "_tkinter"):
            raise
        sys.exit("Thiếu Tkinter. Mở trình cài Python 3.12, chọn Modify rồi bật Tcl/Tk and IDLE.")
    main()
