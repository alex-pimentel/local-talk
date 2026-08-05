"""OpenTelemetry setup for the Local Talk backend.

Instruments FastAPI and httpx to produce distributed traces.
Traces are exported via OTLP to the Jaeger endpoint when available,
or fall back to stdout in development.
"""

import logging
import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

log = logging.getLogger("localtalk")

OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4318")


def setup_opentelemetry(app) -> None:
    resource = Resource(attributes={SERVICE_NAME: "localtalk-backend"})
    provider = TracerProvider(resource=resource)

    if os.getenv("OTEL_DISABLED"):
        provider = TracerProvider(resource=resource)
    else:
        try:
            otlp_exporter = OTLPSpanExporter(endpoint=f"{OTLP_ENDPOINT}/v1/traces")
            provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
        except Exception:
            log.warning("OTLP exporter unavailable, falling back to console")
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provider)

    FastAPIInstrumentor.instrument_app(app)
    HTTPXClientInstrumentor().instrument()

    log.info("OpenTelemetry initialized (endpoint=%s)", OTLP_ENDPOINT)
