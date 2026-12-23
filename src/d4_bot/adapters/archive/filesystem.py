"""Safe local-only archive root creation and canonical paths."""

from __future__ import annotations

import os
from pathlib import Path


class ArchiveRoot:
    def __init__(self, path: Path) -> None:
        self.path = path

    def prepare(self) -> None:
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        for name in ("audios", "transcricoes", "resumos"):
            (self.path / name).mkdir(mode=0o700, exist_ok=True)
        if os.name == "posix":
            os.chmod(self.path, 0o700)

    def path_for(self, kind: str, date: str, session_key: str, filename: str) -> Path:
        if kind not in {"audios", "transcricoes", "resumos"}:
            raise ValueError("Unknown archive category")
        target = self.path / kind / date / session_key / filename
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        return target
