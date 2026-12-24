"""Verifier for explicitly approved local model and binary manifests."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


@dataclass(frozen=True, slots=True)
class ManifestArtifact:
    name: str
    source: str
    version: str
    license: str
    sha256: str


class ManifestInstaller:
    def verify(self, artifact: ManifestArtifact, path: Path) -> None:
        parsed = urlparse(artifact.source)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Manifest source must be HTTPS")
        if not artifact.version or not artifact.license:
            raise ValueError("Manifest requires version and license")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != artifact.sha256:
            raise ValueError("Artifact SHA-256 does not match manifest")
