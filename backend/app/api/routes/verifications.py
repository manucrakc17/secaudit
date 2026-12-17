from fastapi import APIRouter

from app.api.deps import VerificationServiceDep
from app.models.verification import (
    VerificationChallengeResponse,
    VerificationCheckRequest,
    VerificationCheckResponse,
    VerificationRequest,
)

router = APIRouter(prefix="/api/verifications", tags=["verifications"])


@router.post("", response_model=VerificationChallengeResponse)
def create_verification(
    payload: VerificationRequest,
    verification_service: VerificationServiceDep,
) -> VerificationChallengeResponse:
    return verification_service.create_challenge(payload.domain)


@router.post("/check", response_model=VerificationCheckResponse)
async def check_verification(
    payload: VerificationCheckRequest,
    verification_service: VerificationServiceDep,
) -> VerificationCheckResponse:
    return await verification_service.check_verification(
        domain=payload.domain,
        method=payload.method,
    )
