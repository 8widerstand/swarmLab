import sys
import time
from collections.abc import Iterable, Iterator

BAR_WIDTH = 30


def progress(items: Iterable, total: int, label: str, stream=None) -> Iterator:
    stream = stream if stream is not None else sys.stderr
    if not stream.isatty():
        yield from items
        return
    start = time.perf_counter()
    try:
        _draw(stream, label, 0, total, start)
        for done, item in enumerate(items, start=1):
            _draw(stream, label, done, total, start)
            yield item
    finally:
        stream.write("\n")
        stream.flush()


def _draw(stream, label: str, done: int, total: int, start: float):
    share = done / total if total else 1
    filled = int(share * BAR_WIDTH)
    bar = "#" * filled + "-" * (BAR_WIDTH - filled)
    elapsed = time.perf_counter() - start
    stream.write(f"\r{label} [{bar}] {done}/{total} ({int(share * 100)} %), {elapsed:.0f} s")
    stream.flush()
