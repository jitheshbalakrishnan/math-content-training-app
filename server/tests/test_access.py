"""Who may use the API. No web framework needed."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.access import EVERY_FAMILY, Caller, child_in_path, decide, home_device, token_ok  # noqa: E402


@pytest.mark.parametrize("host, expected, cookie, header, ok", [
    ("127.0.0.1", "", None, None, True),           # this Mac, no secret needed
    ("::1", "", None, None, True),
    ("192.168.1.20", "", None, None, False),       # another device without the secret
    ("192.168.1.20", "", "", None, False),         # no secret set: an empty cookie never matches
    ("192.168.1.20", "s3cret", "nope", None, False),
    ("192.168.1.20", "s3cret", "s3cret", None, True),
    ("192.168.1.20", "s3cret", None, "s3cret", True),
    (None, "s3cret", None, None, False),
])
def test_home_device(host, expected, cookie, header, ok):
    assert home_device(host, expected, cookie, header) is ok


@pytest.mark.parametrize("caller, path, ok", [
    (None, "/", True),                             # the page alone holds nothing
    (None, "/api/health", True),
    (None, "/api/auth/start", True),               # signing in
    (None, "/api/auth/verify", True),
    (None, "/api/claude", False),
    (None, "/api/children", False),
    (None, "/docs", False),
    (EVERY_FAMILY, "/api/claude", True),
    (Caller(family_id=2, email="a@b.c"), "/api/children/5", True),   # its family is checked against the database
])
def test_decide(caller, path, ok):
    assert decide(caller, path)[0] is ok


@pytest.mark.parametrize("path, child", [
    ("/api/children", None), ("/api/children/", None), ("/api/children/12", 12),
    ("/api/children/12/mocks/3/start", 12), ("/api/children/12x", None), ("/api/problems/12", None),
])
def test_child_in_path(path, child):
    assert child_in_path(path) == child


def test_an_empty_secret_never_matches():
    assert not token_ok("", "") and not token_ok("", None) and not token_ok("x", None)
