
from collections import defaultdict
from threading import Lock
from time import perf_counter


class PerformanceMonitor:
    """
    Collects in-memory HTTP request performance metrics.
    """

    def __init__(self):
        self.lock = Lock()
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.active_requests = 0
        self.total_response_time_ms = 0.0
        self.max_response_time_ms = 0.0
        self.endpoint_stats = defaultdict(
            lambda: {
                "requests": 0,
                "errors": 0,
                "total_response_time_ms": 0.0,
            }
        )

    def request_started(self):
        with self.lock:
            self.active_requests += 1

    def request_finished(self, method, path, status_code, duration_ms):
        with self.lock:
            self.active_requests = max(0, self.active_requests - 1)
            self.total_requests += 1
            self.total_response_time_ms += duration_ms
            self.max_response_time_ms = max(
                self.max_response_time_ms,
                duration_ms,
            )

            endpoint = self.endpoint_stats[f"{method} {path}"]
            endpoint["requests"] += 1
            endpoint["total_response_time_ms"] += duration_ms

            if status_code >= 400:
                self.failed_requests += 1
                endpoint["errors"] += 1
            else:
                self.successful_requests += 1

    def get_metrics(self):
        with self.lock:
            average = (
                self.total_response_time_ms / self.total_requests
                if self.total_requests else 0.0
            )

            endpoints = {}
            for name, stats in self.endpoint_stats.items():
                count = stats["requests"]
                endpoints[name] = {
                    "requests": count,
                    "errors": stats["errors"],
                    "average_response_time_ms": round(
                        stats["total_response_time_ms"] / count, 2
                    ) if count else 0.0,
                }

            return {
                "total_requests": self.total_requests,
                "successful_requests": self.successful_requests,
                "failed_requests": self.failed_requests,
                "active_requests": self.active_requests,
                "average_response_time_ms": round(average, 2),
                "max_response_time_ms": round(
                    self.max_response_time_ms, 2
                ),
                "endpoint_statistics": endpoints,
                "notice": (
                    "Metrics are collected in memory since the current "
                    "application process started. They reset on restart."
                ),
            }


performance_monitor = PerformanceMonitor()

from starlette.middleware.base import BaseHTTPMiddleware


class PerformanceMonitoringMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        start_time = perf_counter()
        performance_monitor.request_started()

        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = (perf_counter() - start_time) * 1000

            performance_monitor.request_finished(
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                duration_ms=duration_ms,
            )
