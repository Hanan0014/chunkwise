"""Owner tool for invite codes. Uses the database in DATABASE_URL.

uv run python -m app.accounts.cli create-invite --uses 10
uv run python -m app.accounts.cli list-invites
"""

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import accounts
from app.accounts.models import InviteCode
from app.db.session import get_engine


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.accounts.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create-invite", help="create a code with a use limit")
    create.add_argument("--uses", type=int, required=True, help="how many sign-ups it allows")
    commands.add_parser("list-invites", help="show every code and how much it has been used")
    args = parser.parse_args(argv)

    with Session(get_engine()) as session:
        if args.command == "create-invite":
            if args.uses < 1:
                parser.error("--uses must be at least 1")
            code = accounts.create_invite(session, max_uses=args.uses)
            print(f"Invite code: {code}  (allows {args.uses} sign-ups)")
        else:
            for invite in session.scalars(select(InviteCode).order_by(InviteCode.created_at)):
                print(f"{invite.code}  used {invite.uses}/{invite.max_uses}")


if __name__ == "__main__":
    main()
