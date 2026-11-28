"""The emailed sign-in code: the plain parts. The flow itself is in test_api.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import mail, sign_in  # noqa: E402


def test_codes_are_six_digits_and_vary():
    codes = {sign_in.new_code() for _ in range(200)}
    assert all(re.fullmatch(r"\d{6}", c) for c in codes) and len(codes) > 150


def test_emails_are_compared_without_case_or_spaces():
    assert sign_in.normal_email("  Jay@Example.COM ") == "jay@example.com"


def test_a_code_is_stored_only_as_a_hash_tied_to_its_email():
    h = sign_in.code_digest("a@b.c", "123456")
    assert "123456" not in h and h != sign_in.code_digest("x@b.c", "123456")


def test_the_email_says_the_code_and_how_long_it_works():
    msg = mail.code_message("a@b.c", "042917")
    assert "042917" in msg["Subject"] and "042917" in msg.get_content() and f"{sign_in.CODE_MINUTES} minutes" in msg.get_content()
