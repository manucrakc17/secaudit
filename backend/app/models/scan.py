from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from app.models.domain import Domain


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Category(StrEnum):
    HTTP = "http"
    TLS = "tls"
    DNS = "dns"


class ScanStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Finding(BaseModel):
    id: str
    category: Category
    severity: Severity
    title: str
    description: str
    evidence: str
    recommendation: str
    references: list[str] = Field(default_factory=list)


class ScanCreateRequest(BaseModel):
    domain: Domain


class ScanResult(BaseModel):
    id: str
    domain: Domain
    status: ScanStatus
    created_at: datetime
    completed_at: datetime | None = None
    findings: list[Finding] = Field(default_factory=list)
    error: str | None = None
