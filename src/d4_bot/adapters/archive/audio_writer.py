"""Crash-safe per-participant WAV writer using partial files and atomic completion."""

from __future__ import annotations

import hashlib
import os
import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class AudioArtifact:
    path: Path
    checksum: str
    duration_ms: int
    status: str = "complete"


class ParticipantWavWriter:
    def __init__(self, final_path: Path, sample_rate: int = 16_000) -> None:
        self.final_path = final_path
        self.partial_path = final_path.with_suffix(final_path.suffix + ".partial")
        self.sample_rate = sample_rate
        self._file: wave.Wave_write | None = None
        self._frames = 0

    def open(self) -> None:
        self.partial_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._file = wave.open(str(self.partial_path), "wb")
        self._file.setnchannels(1)
        self._file.setsampwidth(2)
        self._file.setframerate(self.sample_rate)

    def write(self, pcm: bytes) -> None:
        if self._file is None:
            raise RuntimeError("Writer is not open")
        self._file.writeframesraw(pcm)
        self._frames += len(pcm) // 2

    def finalize(self) -> AudioArtifact:
        if self._file is not None:
            self._file.close()
            self._file = None
        if self.final_path.exists():
            final = self._metadata(self.final_path)
            if (
                self.partial_path.exists()
                and self._metadata(self.partial_path).checksum != final.checksum
            ):
                raise FileExistsError("A different audio artifact already exists")
            return final
        if not self.partial_path.exists():
            raise RuntimeError("Writer is not open")
        with self.partial_path.open("rb") as stream:
            os.fsync(stream.fileno())
        os.replace(self.partial_path, self.final_path)
        self._fsync_directory()
        return self._metadata(self.final_path)

    def preserve_partial(self) -> Path:
        if self._file is not None:
            self._file.close()
            self._file = None
        return self.partial_path

    def _metadata(self, path: Path) -> AudioArtifact:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        with wave.open(str(path), "rb") as wav:
            duration_ms = int(wav.getnframes() * 1000 / wav.getframerate())
        return AudioArtifact(path, digest, duration_ms)

    def _fsync_directory(self) -> None:
        if os.name == "posix":
            descriptor = os.open(self.final_path.parent, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
