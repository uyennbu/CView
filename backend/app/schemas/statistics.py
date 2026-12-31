"""Pydantic response schemas for Admin Security & System Health statistics."""

from typing import Optional
from pydantic import BaseModel, Field


class SecurityTopCards(BaseModel):
    activeSessions: int = Field(0, ge=0)
    loginSuccessRate: float = Field(100.0, ge=0.0, le=100.0)
    avgLatencyMs: int = Field(0, ge=0)
    criticalErrors: int = Field(0, ge=0)


class AuthBreakdownItem(BaseModel):
    type: str
    label: str
    count: int = Field(0, ge=0)
    percent: float = Field(0.0, ge=0.0, le=100.0)
    color: str


class SessionAndLoginStats(BaseModel):
    authenticatedCount: int = Field(0, ge=0)
    anonymousCount: int = Field(0, ge=0)
    breakdown: list[AuthBreakdownItem] = Field(default_factory=list)


class ApiLatencyStats(BaseModel):
    avgMs: int = Field(0, ge=0)
    p95Ms: int = Field(0, ge=0)
    timeline: list[dict] = Field(default_factory=list)


class SuspiciousIpItem(BaseModel):
    ip: str
    failedCount: int = Field(0, ge=0)
    lastAttempt: str
    blocked: bool = False


class EndpointLatencyItem(BaseModel):
    method: str
    path: str
    ms: int = Field(0, ge=0)


class ServiceErrorSummary(BaseModel):
    service: str
    warning: int = Field(0, ge=0)
    error: int = Field(0, ge=0)
    critical: int = Field(0, ge=0)


class IncidentLogItem(BaseModel):
    id: str
    traceId: str
    time: Optional[str] = None
    date: Optional[str] = None
    severity: str
    service: str
    errorCode: str
    message: str
    resolved: bool = False
    stackTrace: str = ""


class ActivityLogItem(BaseModel):
    id: str
    time: Optional[str] = None
    date: Optional[str] = None
    username: str = "Hệ thống"
    actionType: str
    targetEntity: str
    targetId: str = "—"
    method: str = "—"
    path: str = "—"
    statusCode: Optional[int] = None
    durationMs: Optional[float] = None


class AdminSecurityOverviewResponse(BaseModel):
    """Schema chuẩn hóa cho API GET /api/v1/statistics/admin/security."""

    topCards: SecurityTopCards
    sessionAndLogin: SessionAndLoginStats
    apiLatency: ApiLatencyStats
    suspiciousIps: list[SuspiciousIpItem] = Field(default_factory=list)
    endpointLatencies: list[EndpointLatencyItem] = Field(default_factory=list)
    serviceErrors: list[ServiceErrorSummary] = Field(default_factory=list)
    incidentLogs: list[IncidentLogItem] = Field(default_factory=list)
    activityLogs: list[ActivityLogItem] = Field(default_factory=list)
