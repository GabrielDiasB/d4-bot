"""Deterministic cleanup for tasks, closable resources and subprocesses."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

Shutdown = Callable[[], Awaitable[None]]


class ResourceSupervisor:
    def __init__(self) -> None:
        self._callbacks: list[Shutdown] = []
        self._closed = False

    def register(self, callback: Shutdown) -> None:
        if self._closed:
            raise RuntimeError("Supervisor is closed")
        self._callbacks.append(callback)

    def task(self, task: asyncio.Task[object]) -> None:
        async def stop() -> None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        self.register(stop)

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for callback in reversed(self._callbacks):
            await callback()
