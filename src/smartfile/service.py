from collections.abc import Iterator
from pathlib import Path

from . import opener, repository
from .documents import MetadataOnly
from .reader import Content, read_content
from .scanner import FileInfo, ScanReport, scan
from .search import find as find


def _records(report: ScanReport) -> Iterator[tuple[FileInfo, Content]]:
    for item in report.files:
        try:
            content = read_content(report.root, item)
            if content.notice:
                report.notices[item.relative] = content.notice
        except MetadataOnly as exc:
            report.notices[item.relative] = str(exc)
            content = Content("metadata")
        except (OSError, ValueError) as exc:
            report.errors[item.relative] = str(exc)
            content = Content("error")
        yield item, content


def index(folder: Path, *, preview: bool = False) -> ScanReport:
    report = scan(folder)
    if not preview:
        repository.save(report, _records(report))
    return report


def open_hit(file_id: int, *, folder: bool = False) -> str:
    root, relative = repository.lookup(file_id)
    return opener.open_document(root, relative, folder=folder)
