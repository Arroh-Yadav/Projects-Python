"""Console progress spinner utilities.

Usage:
    from progress import spinner
    with spinner("Analyzing resume"):
        long_running_task()

This file is intentionally dependency-free and works in terminals.
"""

import sys
import threading
import itertools
import time
import contextlib


class _Spinner:
    def __init__(self, text="Processing"):
        self._text = text
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._spin, daemon=True)

    def start(self):
        self._thread.start()

    def _spin(self):
        for ch in itertools.cycle("|/-\\"):
            if self._stop.is_set():
                break
            sys.stdout.write(f"\r{self._text}... {ch}")
            sys.stdout.flush()
            time.sleep(0.1)
        sys.stdout.write("\r" + " " * (len(self._text) + 10) + "\r")
        sys.stdout.flush()

    def stop(self):
        self._stop.set()
        self._thread.join()


@contextlib.contextmanager
def spinner(text="Processing"):
    s = _Spinner(text)
    s.start()
    try:
        yield
    finally:
        s.stop()


# Backwards compatible helper
def show_spinner(text="Processing"):
    return spinner(text)
