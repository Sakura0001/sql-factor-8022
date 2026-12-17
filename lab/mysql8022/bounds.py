"""Bounded execution and cleanup (B16)."""
from __future__ import annotations

import signal
import time
from dataclasses import dataclass, field


@dataclass
class Bounds:
    max_cases_per_shard: int = 32
    statement_timeout: float = 10.0
    run_timeout: float = 900.0
    max_rows: int = 1000
    max_retries: int = 0

    def connect_kwargs(self):
        return {"read_timeout": self.statement_timeout, "write_timeout": self.statement_timeout,
                "connect_timeout": min(10.0, self.statement_timeout)}


class BoundsExceeded(RuntimeError):
    pass


@dataclass
class RunGuard:
    bounds: Bounds
    total_cases: int = 0
    started: float = field(default_factory=time.monotonic)
    interrupted: bool = False
    incomplete_reason: str = None
    executed: int = 0

    def install_sigint(self):
        def handler(signum, frame):  # pragma: no cover - interactive path
            self.interrupted = True
            self.incomplete_reason = "interrupted"
            raise KeyboardInterrupt
        try:
            self.previous = signal.signal(signal.SIGINT, handler)
        except ValueError:  # not in main thread
            self.previous = None

    def restore_sigint(self):
        if getattr(self, "previous", None) is not None:
            signal.signal(signal.SIGINT, self.previous)

    def deadline_check(self):
        if time.monotonic() - self.started > self.bounds.run_timeout:
            self.incomplete_reason = self.incomplete_reason or "run_timeout"
            raise BoundsExceeded("运行超时")

    def case_started(self):
        self.deadline_check()
        self.executed += 1

    def shard_of(self, index):
        size = max(1, self.bounds.max_cases_per_shard)
        return index // size + 1
