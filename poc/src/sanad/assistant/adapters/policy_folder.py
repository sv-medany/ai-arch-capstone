from pathlib import Path

from ..domain.ports import PolicyStore


class PolicyFolder(PolicyStore):
    """The Policy Document Store. A folder here; object storage in production."""

    def __init__(self, folder: Path):
        self.folder = folder

    def documents(self) -> dict[str, str]:
        return {path.name: path.read_text(encoding="utf-8").replace("\r\n", "\n") for path in sorted(self.folder.glob("*.md"))}
