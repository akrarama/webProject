"""Скользящее окно на одном процессе API."""

from collections import defaultdict, deque
from math import ceil
from threading import Lock
from time import monotonic


class Window:
    def __init__(self, maximum: int, seconds: int):
        self.maximum = maximum
        self.seconds = seconds
        self.history = defaultdict(deque)
        self.lock = Lock()
        self.last_cleanup = monotonic()

    def take(self, key) -> int:
        with self.lock:
            now = monotonic()
            if now - self.last_cleanup >= self.seconds:
                self.history = defaultdict(
                    deque,
                    {
                        k: times
                        for k, times in self.history.items()
                        if times[-1] > now - self.seconds
                    },
                )
                self.last_cleanup = now
            times = self.history[key]
            while times and times[0] <= now - self.seconds:
                times.popleft()
            if len(times) >= self.maximum:
                return max(1, ceil(times[0] + self.seconds - now))
            times.append(now)
            return 0

    def clear(self, key):
        with self.lock:
            self.history.pop(key, None)


login_attempts = Window(5, 900)
ai_requests = Window(10, 60)
