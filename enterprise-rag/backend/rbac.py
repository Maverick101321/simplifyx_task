import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, Request, status
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


POLICIES_PATH = Path(__file__).resolve().parent.parent / "data" / "access_policies.json"
JWT_SECRET = os.getenv("JWT_SECRET", "enterprise-rag-secret-key-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))

with POLICIES_PATH.open("r", encoding="utf-8") as handle:
    POLICIES = json.load(handle)

ROLES = POLICIES["roles"]
USERS = POLICIES["users"]
COLLECTIONS = POLICIES["collections"]
SENSITIVE_KEYWORDS = POLICIES["sensitive_keywords"]


def create_access_token(username: str, role: str) -> str:
    if role not in ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported role '{role}'",
        )

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload = {"sub": username, "role": role, "exp": expires_at}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc

    username = payload.get("sub")
    role = payload.get("role")
    if not username or role not in ROLES:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token claims",
        )
    return {"username": username, "role": role}


def validate_login(username: str, role: Optional[str]) -> dict:
    if username in USERS:
        user = USERS[username]
        if role and role != user["role"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User '{username}' is configured as role '{user['role']}', not '{role}'",
            )
        return user

    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unknown users must include a valid role",
        )
    if role not in ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported role '{role}'",
        )
    return {"role": role, "name": username, "department": None}


def get_allowed_collections(role: str) -> list[str]:
    return ROLES.get(role, {}).get("allowed_collections", [])


def can_access_collection(role: str, collection: str) -> bool:
    return collection in get_allowed_collections(role)


def filter_sensitive_content(text: str, role: str) -> str:
    role_permissions = ROLES.get(role, {})

    if not role_permissions.get("can_see_salary", False):
        text = re.sub(
            r"\$[\d,]+(?:\s*[-–]\s*\$[\d,]+)?(?:\s*annually)?",
            "[SALARY REDACTED]",
            text,
        )
        for keyword in SENSITIVE_KEYWORDS["salary_related"]:
            if keyword.lower() in text.lower():
                lines = text.splitlines()
                text = "\n".join(
                    "[REDACTED - Salary information not accessible for your role]"
                    if keyword.lower() in line.lower()
                    else line
                    for line in lines
                )
                break

    if not role_permissions.get("can_see_credentials", False):
        for keyword in SENSITIVE_KEYWORDS["security_sensitive"]:
            if keyword.lower() in text.lower():
                text = re.sub(
                    r"(?i)(password|api.?key|secret|token|credential)[^\n]*",
                    "[CREDENTIAL REDACTED]",
                    text,
                )
                break

    return text


def check_query_sensitivity(query: str, role: str) -> tuple[bool, str]:
    role_permissions = ROLES.get(role, {})
    query_lower = query.lower()

    if not role_permissions.get("can_see_salary", False):
        for keyword in SENSITIVE_KEYWORDS["salary_related"]:
            if keyword in query_lower:
                return True, "Salary information is restricted to HR and Admin roles."

    if not role_permissions.get("can_see_credentials", False):
        for keyword in SENSITIVE_KEYWORDS["security_sensitive"]:
            if keyword in query_lower:
                return True, "Security credential information is restricted to Admin role."

    if not role_permissions.get("can_see_pii", False):
        for keyword in SENSITIVE_KEYWORDS["pii_related"]:
            if keyword in query_lower:
                return True, "Personally identifiable information is restricted."

    return False, ""


class JWTAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()
            try:
                claims = decode_access_token(token)
            except HTTPException as exc:
                return JSONResponse(
                    status_code=exc.status_code,
                    content={"detail": exc.detail},
                )
            request.state.username = claims["username"]
            request.state.role = claims["role"]
        return await call_next(request)
