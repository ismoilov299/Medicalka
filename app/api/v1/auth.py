from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import get_current_user
from app.core.rate_limit import RateLimitExceededError, enforce_rate_limit
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    RegisterResponse,
    Token,
    VerificationTokenResponse,
)
from app.schemas.user import UserCreate, UserRead
from app.services.auth import AuthService, get_auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


async def enforce_login_rate_limit(request: Request) -> None:
    """Throttle login attempts per client IP (bruteforce protection, bonus §2)."""
    identifier = request.client.host if request.client else "unknown"
    try:
        await enforce_rate_limit(identifier)
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts; please try again later",
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: UserCreate,
    service: AuthService = Depends(get_auth_service),
) -> RegisterResponse:
    return await service.register(data)


@router.post("/login", response_model=Token)
async def login(
    data: LoginRequest,
    _: None = Depends(enforce_login_rate_limit),
    service: AuthService = Depends(get_auth_service),
) -> Token:
    return await service.login(data)


@router.get("/me", response_model=UserRead)
async def read_me(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/verify-email", response_model=MessageResponse)
async def verify_email(
    token: str,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return await service.verify_email(token)


@router.post("/resend-verification", response_model=VerificationTokenResponse)
async def resend_verification(
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> VerificationTokenResponse:
    return await service.resend_verification(user)
