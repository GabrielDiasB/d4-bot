"""Application entry point and deterministic lifecycle skeleton.

Adapters are deliberately not composed here until their implementations are available.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

logger = logging.getLogger(__name__)
ShutdownCallback = Callable[[], Awaitable[None]]


class ApplicationLifecycle:
    """Coordinates shutdown callbacks registered by future infrastructure adapters."""

    def __init__(self) -> None:
        self._shutdown_callbacks: list[ShutdownCallback] = []
        self._closed = False

    def register_shutdown_callback(self, callback: ShutdownCallback) -> None:
        """Register a callback to run once, in reverse registration order."""
        if self._closed:
            raise RuntimeError("The application lifecycle is already closed.")
        self._shutdown_callbacks.append(callback)

    async def close(self) -> None:
        """Release registered resources without preventing later callbacks from running."""
        if self._closed:
            return
        self._closed = True
        failures: list[Exception] = []
        for callback in reversed(self._shutdown_callbacks):
            try:
                await callback()
            except Exception as error:  # pragma: no cover - depends on future adapters
                failures.append(error)
                logger.exception("Application resource shutdown failed")
        if failures:
            raise ExceptionGroup("Application shutdown failed", failures)


async def run() -> None:
    """Run the uncomposed application shell and release its resources cleanly."""
    lifecycle = ApplicationLifecycle()
    try:
        logger.info("D4 Bot application shell started")
    finally:
        await lifecycle.close()


def main() -> None:
    """Start the local application shell."""
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run())


if __name__ == "__main__":
    main()
