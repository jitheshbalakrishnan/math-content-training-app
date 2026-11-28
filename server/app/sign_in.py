"""Signing in with a code sent by email. No passwords.

A grown-up whose email is in family_emails asks for a code. The server emails six digits that
work once, for ten minutes, with five tries; asking again replaces the old code. A right code
starts a session: a random token kept in an httponly cookie and stored here only as a hash,
good for 90 days. Emails are added with scripts/allow_email.py.
"""
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .access import Caller
from .models import FamilyEmail, SignInCode, WebSession
from .service import Problem

CODE_MINUTES = 10
MAX_TRIES = 5
CODES_PER_WINDOW = 3          # codes one email may ask for ...
WINDOW_MINUTES = 15           # ... in this many minutes
SESSION_DAYS = 90


def normal_email(email: str) -> str:
    return email.strip().lower()


def new_code() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def code_digest(email: str, code: str) -> str:
    return digest(f"{email}:{code}")


def start(db: Session, email: str, now: datetime) -> str | None:
    """A new code for an allowed email, or None for any other email. The page is told the same
    thing either way, so it cannot be used to find out who is on the list."""
    email = normal_email(email)
    if db.get(FamilyEmail, email) is None:
        return None
    recent = db.scalar(select(func.count()).select_from(SignInCode)
                       .where(SignInCode.email == email, SignInCode.created_at > now - timedelta(minutes=WINDOW_MINUTES)))
    if recent >= CODES_PER_WINDOW:
        raise Problem(429, "Too many codes asked for. Wait a few minutes, then try again.")
    code = new_code()
    db.add(SignInCode(email=email, code_hash=code_digest(email, code), created_at=now,
                      expires_at=now + timedelta(minutes=CODE_MINUTES)))
    return code


def verify(db: Session, email: str, code: str, now: datetime) -> str:
    """A new session token for the right code. A wrong try is counted even though it fails."""
    email, code = normal_email(email), re.sub(r"\s", "", code)
    row = db.scalars(select(SignInCode).where(SignInCode.email == email)
                     .order_by(SignInCode.created_at.desc(), SignInCode.id.desc()).limit(1).with_for_update()).first()
    if row is None or row.used_at is not None or row.expires_at <= now or row.tries >= MAX_TRIES:
        raise Problem(400, "That code has run out. Ask for a new one.")
    if not hmac.compare_digest(row.code_hash, code_digest(email, code)):
        row.tries += 1
        raise Problem(400, "That code isn't right. Check the email and try again.", keep=True)
    row.used_at = now
    token = secrets.token_urlsafe(32)
    db.add(WebSession(token_hash=digest(token), email=email, created_at=now, expires_at=now + timedelta(days=SESSION_DAYS)))
    return token


def caller_for(db: Session, token: str, now: datetime) -> Caller | None:
    """Who a session cookie belongs to, or None if it is unknown or has run out."""
    row = db.execute(select(WebSession.email, FamilyEmail.family_id)
                     .join(FamilyEmail, FamilyEmail.email == WebSession.email)
                     .where(WebSession.token_hash == digest(token), WebSession.expires_at > now)).first()
    return Caller(family_id=row.family_id, email=row.email) if row else None


def sign_out(db: Session, token: str) -> None:
    db.execute(delete(WebSession).where(WebSession.token_hash == digest(token)))
