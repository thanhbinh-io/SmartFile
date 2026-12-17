"""Quét metadata của tệp thường. Không đọc nội dung hoặc ghi vào thư mục gốc."""
from dataclasses import dataclass, field
import os
from pathlib import Path
import stat

from .paths import checked_root, is_link, state_dir


@dataclass(frozen=True)
class FileInfo:
    relative: str
    size: int
    modified_ns: int


@dataclass
class ScanReport:
    root: Path
    files: list[FileInfo] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    skipped: int = 0
    notices: dict[str, str] = field(default_factory=dict)


def scan(folder: Path) -> ScanReport:
    root = checked_root(folder)
    excluded = state_dir()
    report = ScanReport(root)
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            if (is_link(directory.lstat()) or directory == excluded
                    or directory.resolve(strict=True) != directory):
                if directory == root:
                    raise OSError("Thư mục gốc đã thay đổi.")
                report.skipped += 1
                continue
            with os.scandir(directory) as entries:
                for entry in entries:
                    path = directory / entry.name
                    relative = path.relative_to(root).as_posix()
                    try:
                        info = entry.stat(follow_symlinks=False)
                        if path == excluded or is_link(info):
                            report.skipped += 1
                        elif stat.S_ISDIR(info.st_mode):
                            pending.append(path)
                        elif stat.S_ISREG(info.st_mode):
                            report.files.append(FileInfo(
                                relative, info.st_size, info.st_mtime_ns
                            ))
                        else:
                            report.skipped += 1
                    except OSError as exc:
                        report.errors[relative] = str(exc)
        except OSError as exc:
            if directory == root:
                raise
            report.errors[directory.relative_to(root).as_posix()] = str(exc)

    report.files.sort(key=lambda item: item.relative)
    return report
