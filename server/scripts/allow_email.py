"""Who may sign in with an emailed code, and which family each email sees. Run from server/:

    uv run python scripts/allow_email.py list
    uv run python scripts/allow_email.py add you@gmail.com                      # the only family there is
    uv run python scripts/allow_email.py add aunt@example.com --family Family   # a family by name
    uv run python scripts/allow_email.py add friend@example.com --new-family "The Lees"
    uv run python scripts/allow_email.py remove friend@example.com              # also signs them out

A new family starts with no children; its grown-up adds them from the picker after signing in.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import func, select  # noqa: E402

from app.db import Session  # noqa: E402
from app.models import Child, Family, FamilyEmail  # noqa: E402
from app.sign_in import normal_email  # noqa: E402


def pick_family(db, name: str | None, new: str | None) -> Family:
    if new:
        if db.scalars(select(Family).where(func.lower(Family.name) == new.lower())).first():
            sys.exit(f'There is already a family called "{new}". Use --family "{new}".')
        fam = Family(name=new)
        db.add(fam)
        db.flush()
        return fam
    if name:
        fam = db.scalars(select(Family).where(func.lower(Family.name) == name.lower())).first()
        if not fam:
            sys.exit(f'No family called "{name}". Run "list" to see them, or use --new-family.')
        return fam
    fams = db.scalars(select(Family)).all()
    if len(fams) != 1:
        sys.exit("Say which family with --family NAME (or --new-family NAME). Run \"list\" to see them." if fams
                 else "There is no family yet. Use --new-family NAME.")
    return fams[0]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    add = sub.add_parser("add")
    add.add_argument("email")
    group = add.add_mutually_exclusive_group()
    group.add_argument("--family")
    group.add_argument("--new-family")
    rm = sub.add_parser("remove")
    rm.add_argument("email")
    args = ap.parse_args()

    with Session() as db:
        if args.cmd == "list":
            for fam in db.scalars(select(Family).order_by(Family.id)):
                kids = db.scalars(select(Child.first_name).where(Child.family_id == fam.id).order_by(Child.id)).all()
                emails = db.scalars(select(FamilyEmail.email).where(FamilyEmail.family_id == fam.id).order_by(FamilyEmail.email)).all()
                print(f"{fam.name} (family {fam.id})\n  children: {', '.join(kids) or 'none'}\n  can sign in: {', '.join(emails) or 'nobody'}")
            return
        email = normal_email(args.email)
        if args.cmd == "add":
            if "@" not in email:
                sys.exit(f"{args.email} does not look like an email address.")
            if (row := db.get(FamilyEmail, email)) is not None:
                sys.exit(f"{email} can already sign in (family {row.family_id}).")
            fam = pick_family(db, args.family, args.new_family)
            db.add(FamilyEmail(email=email, family_id=fam.id))
            db.commit()
            print(f"{email} can now sign in and sees the {fam.name} family.")
        else:
            row = db.get(FamilyEmail, email)
            if row is None:
                sys.exit(f"{email} is not on the list.")
            db.delete(row)
            db.commit()
            print(f"{email} can no longer sign in, and is signed out everywhere.")


if __name__ == "__main__":
    main()
