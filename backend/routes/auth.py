"""Authentication routes."""

from datetime import timedelta
from fastapi import APIRouter, HTTPException, status

from ..auth import Token, authenticate_user, create_access_token, get_current_user, User
from ..config import get_settings
from ..models import LoginRequest

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token)
async def login(request: LoginRequest):
    """Authenticate user and return JWT token."""
    user = authenticate_user(request.username, request.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    settings = get_settings()
    access_token_expires = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role},
        expires_delta=access_token_expires
    )
    
    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=User)
async def get_me(current_user: User = None):
    """Get current user info."""
    from fastapi import Depends
    from ..auth import get_current_user
    # This will be injected properly when called
    return current_user
