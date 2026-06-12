"""OpenTelemetry: spans en todas las operaciones del servicio.

Si OTEL_EXPORTER_OTLP_ENDPOINT no está definido (Fase 1, sin collector
todavía), el servicio arranca sin exporter — los spans se generan pero
no se mandan a ningún lado. En Fase 3 solo defines la env var y listo.
"""

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.config import get_settings

SERVICE_NAME = "auth-service"


def setup_telemetry(app: FastAPI) -> None:
    settings = get_settings()
    provider = TracerProvider(
        resource=Resource.create({"service.name": SERVICE_NAME})
    )
    if settings.otel_exporter_otlp_endpoint:
        provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
            )
        )
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)


def get_tracer() -> trace.Tracer:
    return trace.get_tracer(SERVICE_NAME)
