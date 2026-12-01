"""Idempotently seed the frontend's Aman example into PostgreSQL for development."""

from datetime import date
from decimal import Decimal
from secrets import token_urlsafe
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import func, select

from app.core.security import hash_password
from app.database.database import SessionLocal
from app.models.account import Account
from app.models.transaction import Transaction
from app.models.user import User

USER_EMAIL = "aman.sharma@example.com"
USER_NAME = "Aman Sharma"
SEED_NAMESPACE = "https://financebuddy.example/dev-seed/v1"

ACCOUNT_SAMPLES = (
    ("HDFC Bank", "savings", Decimal("79500.00")),
    ("ICICI Bank", "bank", Decimal("124800.00")),
    ("Everyday wallet", "digital_wallet", Decimal("6200.00")),
)

TRANSACTION_SAMPLES = (
    ("2026-10-06", "Salary · Acme Studio", "Income", "income", "85000.00", "ICICI Bank"),
    ("2026-10-05", "Blue Tokai Coffee", "Food & dining", "expense", "485.00", "HDFC Bank"),
    ("2026-10-04", "Uber India", "Transport", "expense", "320.00", "HDFC Bank"),
    ("2026-10-03", "BigBasket", "Groceries", "expense", "1840.00", "Everyday wallet"),
    ("2026-10-02", "Netflix subscription", "Entertainment", "expense", "649.00", "HDFC Bank"),
    ("2026-10-01", "Rent · Cedar Homes", "Bills & utilities", "expense", "22000.00", "ICICI Bank"),
    ("2026-09-29", "Freelance · Studio North", "Income", "income", "18500.00", "ICICI Bank"),
    ("2026-09-28", "Myntra", "Shopping", "expense", "2499.00", "HDFC Bank"),
)


def stable_id(value: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"{SEED_NAMESPACE}/{value}")


def main() -> None:
    if SessionLocal is None:
        raise SystemExit("DATABASE_URL is not configured.")

    with SessionLocal() as db:
        by_name = list(
            db.scalars(select(User).where(func.lower(User.name) == USER_NAME.casefold())).all()
        )
        by_email = db.scalar(select(User).where(func.lower(User.email) == USER_EMAIL))
        candidates = {user.id: user for user in by_name}
        if by_email is not None:
            candidates[by_email.id] = by_email
        if len(candidates) > 1:
            raise SystemExit("Multiple Aman/email matches found; refusing to seed an ambiguous user.")

        if candidates:
            user = next(iter(candidates.values()))
            if user.name.casefold() != USER_NAME.casefold():
                raise SystemExit("The demo email belongs to a different name; refusing to modify it.")
        else:
            user = User(
                id=stable_id("user/aman-sharma"),
                name=USER_NAME,
                email=USER_EMAIL,
                # No usable password is retained; this seeded profile is not for login.
                hashed_password=hash_password(token_urlsafe(48)),
            )
            db.add(user)
            db.flush()

        accounts: dict[str, Account] = {}
        for name, account_type, balance in ACCOUNT_SAMPLES:
            account = db.scalar(
                select(Account).where(Account.user_id == user.id, Account.account_name == name)
            )
            if account is None:
                account = Account(
                    id=stable_id(f"account/{name}"),
                    user_id=user.id,
                    account_name=name,
                    account_type=account_type,
                    currency="INR",
                    opening_balance=balance,
                    current_balance=balance,
                )
                db.add(account)
                db.flush()
            accounts[name] = account

        for day, description, category, kind, amount, account_name in TRANSACTION_SAMPLES:
            transaction_id = stable_id(f"transaction/{day}/{description}")
            if db.get(Transaction, transaction_id) is not None:
                continue
            db.add(
                Transaction(
                    id=transaction_id,
                    user_id=user.id,
                    account_id=accounts[account_name].id,
                    transaction_type=kind,
                    amount=Decimal(amount),
                    category=category,
                    description=description,
                    transaction_date=date.fromisoformat(day),
                    merchant=None,
                    notes=None,
                )
            )

        db.commit()
        print(f"Seeded Aman user ID: {user.id}")
        print(f"Aman account rows: {len(accounts)}")
        print(f"Aman sample transaction rows: {len(TRANSACTION_SAMPLES)} (repeated runs do not duplicate them)")


if __name__ == "__main__":
    main()
