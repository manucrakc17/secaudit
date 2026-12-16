from enum import StrEnum

from pydantic import BaseModel

from app.models.domain import Domain


class VerificationMethod(StrEnum):
    DNS_TXT = "dns_txt"
    WELL_KNOWN = "well_known"


class VerificationRequest(BaseModel):
    domain: Domain


class VerificationChallengeResponse(BaseModel):
    domain: Domain
    token: str
    txt_host: str
    txt_value: str
    well_known_url: str
    well_known_content: str


class VerificationCheckRequest(BaseModel):
    domain: Domain
    method: VerificationMethod | None = None


class VerificationCheckResponse(BaseModel):
    domain: Domain
    verified: bool
    method: VerificationMethod | None = None
    detail: str
