"""Who may use the API.

- This Mac: always allowed, and sees every family.
- A device at home that has the APP_TOKEN cookie (open /?token=<APP_TOKEN> once): sees every family.
- A grown-up signed in with an emailed code (app/sign_in.py): sees only their own family's children.

Anyone else may load the page and sign in, nothing more.
"""
import hmac
import re
from dataclasses import dataclass

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
COOKIE = "mct_token"
HEADER = "x-app-token"
SESSION_COOKIE = "mct_session"
OPEN_TO_ALL = {"/", "/favicon.ico", "/api/health",           # the page and its check hold no data and no key
               "/api/auth/start", "/api/auth/verify", "/api/auth/me", "/api/auth/sign-out"}
CHILD_PATH = re.compile(r"^/api/children/(\d+)(?:/|$)")


@dataclass(frozen=True)
class Caller:
    family_id: int | None = None      # None: every family (this Mac, or a home device with the token)
    email: str | None = None


EVERY_FAMILY = Caller()


def token_ok(expected: str, presented: str | None) -> bool:
    return bool(expected) and presented is not None and hmac.compare_digest(expected.encode(), presented.encode())


def home_device(host: str | None, expected: str, cookie: str | None, header: str | None) -> bool:
    """This Mac, or a device that has the home secret."""
    return host in LOOPBACK or token_ok(expected, cookie) or token_ok(expected, header)


def decide(caller: Caller | None, path: str) -> tuple[bool, str]:
    """(allowed, reason shown when not)."""
    if caller is not None or path in OPEN_TO_ALL:
        return True, ""
    return False, "Sign in with your email first."


def child_in_path(path: str) -> int | None:
    """The child a /api/children/{id}... path is about, so a family can be kept to its own."""
    m = CHILD_PATH.match(path)
    return int(m.group(1)) if m else None
