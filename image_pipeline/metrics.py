"""In-process counters and timing summaries."""
import time
from collections import Counter, defaultdict


class Metrics:
    def __init__(self):
        self.counters = Counter()
        self.timings = defaultdict(list)
        self.started_at = time.time()

    def increment(self, name, amount=1):
        self.counters[name] += amount
        return self.counters[name]

    def record_timing(self, name, milliseconds):
        self.timings[name].append(float(milliseconds))

    def timer(self, name):
        return _Timer(self, name)

    def summary(self):
        timings = {}
        for name, values in self.timings.items():
            timings[name] = {
                "count": len(values),
                "total_ms": round(sum(values), 3),
                "mean_ms": round(sum(values) / len(values), 3) if values else 0,
                "min_ms": round(min(values), 3) if values else 0,
                "max_ms": round(max(values), 3) if values else 0,
            }
        return {"counters": dict(self.counters), "timings": timings,
                "uptime_seconds": round(time.time() - self.started_at, 3)}

    def reset(self):
        self.counters.clear()
        self.timings.clear()
        self.started_at = time.time()


class _Timer:
    def __init__(self, metrics, name):
        self.metrics, self.name = metrics, name

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.metrics.record_timing(self.name,
                                   (time.perf_counter() - self.start) * 1000)
        return False
