"""Tạo bản di động và bộ cài cho Windows. Chạy từ môi trường đã cài đúng thư viện."""
import argparse
from importlib.util import find_spec
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from smartfile.release import VERSION, ICON

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ai", action="store_true", help="Kèm thư viện AI, tách trọng số")
    ap.add_argument("--iscc", type=Path, help="Đường dẫn Inno Setup 6 ISCC.exe")
    args = ap.parse_args()
    if sys.platform != "win32" or sys.maxsize < 2**32:
        ap.error("Cần Windows 64-bit để tạo EXE.")
    modules = ["PyInstaller","tkinter","watchdog","docx","pypdf","psutil"]
    if args.ai:
        modules += ["torch","transformers","safetensors","huggingface_hub"]
    missing = [m for m in modules if find_spec(m) is None]
    if missing:
        ap.error("Thiếu thư viện " + ", ".join(missing))
    edition = "AI" if args.ai else "Core"
    dest = ROOT / "dist"
    dest.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=f"SmartFile-{VERSION}-{edition}-",dir=dest))
    print("Đầu ra", out, flush=True)
    with tempfile.TemporaryDirectory(prefix="smartfile-work-") as tmp:
        cmd = [sys.executable, "-m", "PyInstaller", "--onedir", "--windowed", "--noupx",
               "--name", "SmartFile", "--icon", str(ICON), "--workpath", tmp,
               "--specpath", tmp, "--distpath", str(out), "--paths", str(ROOT / "src"),
               "--add-data", str(ICON) + os.pathsep + "smartfile",
               "--collect-data", "docx", "--hidden-import", "watchdog.observers.read_directory_changes"]
        if args.ai:
            if find_spec("kernels") is not None:
                cmd += ["--collect-data", "kernels"]
            cmd += ["--collect-data", "transformers","--collect-submodules","transformers.models.qwen2","--collect-submodules","transformers.models.xlm_roberta","--collect-submodules","transformers.models.auto","--collect-submodules","transformers.generation","--recursive-copy-metadata","transformers",
                    "--collect-all", "tokenizers", "--copy-metadata","torch",
                    "--copy-metadata","safetensors","--copy-metadata","huggingface-hub"]
        else:
            for lib in ("torch","transformers","huggingface_hub","safetensors","numpy","matplotlib","pandas"):
                cmd += ["--exclude-module",lib]
        subprocess.run(cmd+[str(ROOT/"scripts/desktop_entry.py")],cwd=ROOT,check=True)
        payload = out/"SmartFile"
        if any(p.suffix.lower() in {".safetensors",".gguf",".sqlite",".sqlite3"} for p in payload.rglob("*")):
            raise SystemExit("Phát hiện dữ liệu trong bản đóng gói. Không phát hành.")
        log = out / "self-test.txt"
        env = dict(os.environ, SMARTFILE_TEST_LOG=str(log), SMARTFILE_TEST_AI=str(int(args.ai)),
                   LOCALAPPDATA=tmp, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        subprocess.run([str(payload/"SmartFile.exe"),"--self-test"],cwd=tmp,env=env,timeout=240,check=True)
        print("Đã kiểm tra khởi động",payload/"SmartFile.exe")
    iscc = args.iscc or shutil.which("ISCC.exe")
    if not iscc:
        for env,sub in [("LOCALAPPDATA","Programs/Inno Setup 6"),("ProgramFiles(x86)","Inno Setup 6"),("ProgramFiles","Inno Setup 6")]:
            if os.getenv(env):
                path = Path(os.environ[env])/sub/"ISCC.exe"
                if path.is_file():
                    iscc = path
                    break
    if iscc:
        subprocess.run([str(iscc),f"/DEdition={edition}",f"/DVersion={VERSION}",
                        f"/DOut={out}",f"/DIcon={ICON}",f"/DPayload={payload}",
                        str(ROOT/"scripts/SmartFile.iss")],check=True)
        print("Thư mục chứa bộ cài",out)
    else:
        print("Chưa có Inno Setup 6. Đã tạo bản di động, cần giữ cả thư mục SmartFile.")
if __name__ == "__main__":
    main()
