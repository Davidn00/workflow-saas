"""Request correlation and Prometheus application metrics."""

from contextvars import ContextVar

from prometheus_client import Counter, Histogram

# The request ID is available to every log generated during the request.
request_id_context: ContextVar[str] = ContextVar(
    "workflow_request_id",
    default="",
)

HTTP_REQUESTS = Counter(
    "workflow_http_requests_total",
    "Total HTTP requests processed by the API.",
    ["method", "route", "status"],
)

HTTP_REQUEST_DURATION = Histogram(
    "workflow_http_request_duration_seconds",
    "HTTP request duration in seconds.",
    ["method", "route"],
    buckets=(
        0.01,
        0.025,
        0.05,
        0.1,
        0.25,
        0.5,
        1.0,
        2.5,
        5.0,
        10.0,
    ),
)
