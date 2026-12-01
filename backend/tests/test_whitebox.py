
"""White-box unit tests for FinanceBuddy."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.schemas.transaction import TransactionCreate
from app.services.loan_service import LoanService, add_months
from app.services.user_service import UserService


# 1. EMI Calculation Testing

class TestLoanCalculations:

    def test_zero_interest(self):
        assert LoanService.calculate_emi(
            Decimal("1200"), Decimal("0"), 12
        ) == Decimal("100.00")

    def test_positive_interest(self):
        assert LoanService.calculate_emi(
            Decimal("10000"), Decimal("12"), 12
        ) == Decimal("888.49")

    @pytest.mark.parametrize("p,r,n", [
        (Decimal("0"), Decimal("5"), 12),
        (Decimal("-1"), Decimal("5"), 12),
        (Decimal("100"), Decimal("5"), 0),
        (Decimal("100"), Decimal("-1"), 12),
    ])
    def test_invalid_inputs(self, p, r, n):
        with pytest.raises(ValueError):
            LoanService.calculate_emi(p, r, n)


# 2. Date Calculation Testing

class TestDateCalculation:

    def test_next_year(self):
        assert add_months(date(2026, 11, 15), 3) == date(2027, 2, 15)

    def test_february_boundary(self):
        assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)

    def test_leap_year(self):
        assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)

    def test_zero_months(self):
        d = date(2026, 6, 20)
        assert add_months(d, 0) == d


# 3. User Logic Testing

class TestUserLogic:

    @pytest.mark.parametrize("email,expected", [
        (" USER@EXAMPLE.COM ", "user@example.com"),
        ("Student@College.EDU", "student@college.edu"),
        ("test@example.com", "test@example.com"),
    ])
    def test_email_normalization(self, email, expected):
        assert UserService.normalize_email(email) == expected

    def test_password_hashing(self):
        password = "Strong-Test-Password-42!"
        hashed = hash_password(password)

        assert hashed != password
        assert verify_password(password, hashed)
        assert not verify_password("wrong-password", hashed)


# 4. Transaction Condition Testing

class TestTransactionValidation:

    def payload(self, **kwargs):
        data = {
            "account_id": uuid4(),
            "transaction_type": "expense",
            "amount": "25.50",
            "category": "Food",
            "description": "Lunch",
            "transaction_date": "2026-11-15",
        }
        data.update(kwargs)
        return data

    def test_valid_expense(self):
        t = TransactionCreate(**self.payload())
        assert t.transaction_type == "expense"

    def test_valid_transfer(self):
        source = uuid4()
        destination = uuid4()

        t = TransactionCreate(**self.payload(
            account_id=source,
            transaction_type="transfer",
            destination_account_id=destination,
        ))
        assert t.destination_account_id == destination

    def test_transfer_without_destination(self):
        with pytest.raises(ValidationError):
            TransactionCreate(**self.payload(
                transaction_type="transfer"
            ))

    def test_expense_with_destination(self):
        with pytest.raises(ValidationError):
            TransactionCreate(**self.payload(
                destination_account_id=uuid4()
            ))

    def test_same_source_and_destination(self):
        account = uuid4()

        with pytest.raises(ValidationError):
            TransactionCreate(**self.payload(
                account_id=account,
                transaction_type="transfer",
                destination_account_id=account,
            ))

    def test_zero_transaction_amount(self):
        with pytest.raises(ValidationError):
            TransactionCreate(**self.payload(amount="0"))


# 5. JWT Security Testing

class TestJwtSecurity:

    def test_token_creation_and_decoding(self):
        user_id = uuid4()
        session_id = uuid4()

        token = create_access_token(
            user_id=user_id,
            session_id=session_id,
            expires_at=datetime.now(UTC) + timedelta(minutes=15),
        )

        claims = decode_access_token(token)

        assert claims["sub"] == str(user_id)
        assert claims["jti"] == str(session_id)
        assert "exp" in claims

    def test_invalid_token(self):
        with pytest.raises(HTTPException) as error:
            decode_access_token("invalid.token.value")

        assert error.value.status_code == 401
