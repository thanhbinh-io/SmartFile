from pathlib import Path

from . import opener, repository
from .scanner import ScanReport, scan
from .search import find as find


def index(folder: Path, *, preview: bool = False) -> ScanReport:
    report = scan(folder)
    if not preview:
        repository.save(report)
    return report


def open_hit(file_id: int, *, folder: bool = False) -> str:
    root, relative = repository.lookup(file_id)
    return opener.open_document(root, relative, folder=folder)
