from fastapi import Depends, HTTPException, status, Cookie
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.core.auth import verify_token


# ============================================================
# AUTHENTICATION
# ============================================================

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    auto_error=False
)


# ============================================================
# CURRENT USER
# ============================================================

def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    access_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> User:
    """
    Return the currently authenticated user.

    Authentication can come from either:

    1. Authorization: Bearer <JWT>
       Used by API clients.

    2. access_token HTTP-only cookie
       Used by browser-based pages.
    """

    # --------------------------------------------------------
    # Prefer Authorization header
    # --------------------------------------------------------

    authentication_token = token

    # --------------------------------------------------------
    # Fall back to browser cookie
    # --------------------------------------------------------

    if not authentication_token:
        authentication_token = access_token

    # --------------------------------------------------------
    # No authentication supplied
    # --------------------------------------------------------

    if not authentication_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # --------------------------------------------------------
    # Verify JWT
    # --------------------------------------------------------

    payload = verify_token(authentication_token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # --------------------------------------------------------
    # Get email from JWT
    # --------------------------------------------------------

    email = payload.get("sub")

    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token does not contain a user.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # --------------------------------------------------------
    # Find user
    # --------------------------------------------------------

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    return user
