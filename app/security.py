from datetime import timedelta
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from .config import get_settings
from .models import RevokedToken, User, new_id, now
from .repositories import get_repo

hasher = PasswordHash.recommended()
DUMMY_HASH = hasher.hash("timing-equalizer")
bearer = HTTPBearer(auto_error=False)
UNAUTHORIZED = HTTPException(401, "Not authenticated", {"WWW-Authenticate": "Bearer"})

def create_token(user_id: str) -> str:
    s = get_settings()
    claims = {"sub": user_id, "jti": new_id(), "exp": now() + timedelta(minutes=s.token_minutes)}
    return jwt.encode(claims, s.jwt_secret.get_secret_value(), algorithm="HS256")

def token_claims(cred: HTTPAuthorizationCredentials | None = Depends(bearer), repo=Depends(get_repo)):
    if not cred:
        raise UNAUTHORIZED
    try:
        claims = jwt.decode(cred.credentials, get_settings().jwt_secret.get_secret_value(),
                            algorithms=["HS256"], options={"require": ["sub", "jti", "exp"]})
    except jwt.InvalidTokenError:
        raise UNAUTHORIZED
    if repo.get(RevokedToken, claims["jti"]):
        raise UNAUTHORIZED
    return claims

def current_user(claims=Depends(token_claims), repo=Depends(get_repo)) -> User:
    user = repo.get(User, claims["sub"])
    if not user:
        raise UNAUTHORIZED
    return user
