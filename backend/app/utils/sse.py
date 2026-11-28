"""Keep long model calls alive without creating detached background jobs."""
import asyncio
import json
from contextlib import suppress


async def encode_with_heartbeat(events, interval: float = 15):
    iterator = events.__aiter__()
    pending = None
    try:
        pending = asyncio.create_task(anext(iterator))
        # Start the owned iterator before emitting headers, so disconnect cleanup
        # reaches its finally block and releases its session lock.
        await asyncio.sleep(0)
        yield ": connected\n\n"
        while True:
            if pending is None:
                pending = asyncio.create_task(anext(iterator))
            done, _ = await asyncio.wait({pending}, timeout=interval)
            if not done:
                yield ": ping\n\n"
                continue
            try:
                event = pending.result()
            except StopAsyncIteration:
                return
            pending = None
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
    finally:
        if pending is not None:
            pending.cancel()
            with suppress(asyncio.CancelledError, StopAsyncIteration):
                await pending
        if hasattr(iterator, "aclose"):
            await iterator.aclose()
