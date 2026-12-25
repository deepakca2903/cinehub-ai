"""Pydantic response schemas for root and health endpoints."""

from pydantic import BaseModel, Field


class RootResponse(BaseModel):
    app: str
    version: str
    phase: str
    status: str
    message: str
    docs_url: str | None


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    timestamp: str
    message: str


class DatabaseHealthResponse(BaseModel):
    status: str
    database: str
    host: str
    connected: bool
    latency_ms: float | None = Field(default=None)
    mysql_version: str | None = Field(default=None)
    message: str
