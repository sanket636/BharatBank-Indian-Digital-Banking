from decimal import Decimal
from uuid import uuid4
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import (
    BankAccount,
    Beneficiary,
    Transfer,
    LedgerEntry,
)

from .services import make_transfer


class MoneyTransferTests(TestCase):

    # =================================================
    # TEST SETUP
    # =================================================

    def setUp(self):

        self.user = User.objects.create_user(
            username="banktest",
            password="Test@12345",
        )

        self.account = BankAccount.objects.create(
            user=self.user,
            account_number="BB12345678901234",
            balance=Decimal("100000.00"),
        )

        self.beneficiary = Beneficiary.objects.create(
            user=self.user,
            name="Test Beneficiary",
            account_number="987654321012",
            ifsc_code="SBIN0001234",
            upi_id="test@upi",
        )

    # =================================================
    # 1. SUCCESSFUL TRANSFER
    # =================================================

    def test_successful_transfer(self):

        transfer = make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "1000.00",
            "UPI",
        )

        self.account.refresh_from_db()

        self.assertEqual(
            transfer.status,
            "SUCCESS",
        )

        self.assertEqual(
            self.account.balance,
            Decimal("99000.00"),
        )

        self.assertEqual(
            LedgerEntry.objects.filter(
                transfer=transfer
            ).count(),
            2,
        )

    # =================================================
    # 2. INSUFFICIENT BALANCE
    # =================================================

    def test_insufficient_balance(self):

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "150000.00",
                "IMPS",
            )

        self.account.refresh_from_db()

        self.assertEqual(
            self.account.balance,
            Decimal("100000.00"),
        )

        self.assertEqual(
            Transfer.objects.count(),
            0,
        )

    # =================================================
    # 3. ZERO AMOUNT REJECTION
    # =================================================

    def test_zero_amount_rejected(self):

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "0",
                "UPI",
            )

        self.assertEqual(
            Transfer.objects.count(),
            0,
        )

    # =================================================
    # 4. FRAUD FLAGGED TRANSACTION
    # =================================================

    def test_flagged_transfer_should_not_debit_balance(self):

        transfer = make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "75000.00",
            "NEFT",
        )

        self.account.refresh_from_db()

        self.assertEqual(
            transfer.status,
            "FLAGGED",
        )

        self.assertGreaterEqual(
            transfer.risk_score,
            60,
        )

        self.assertEqual(
            self.account.balance,
            Decimal("100000.00"),
        )

        self.assertEqual(
            LedgerEntry.objects.filter(
                transfer=transfer
            ).count(),
            0,
        )

    # =================================================
    # 5. DUPLICATE TRANSFER PREVENTION
    # =================================================

    def test_duplicate_transfer_should_not_debit_twice(self):

        idempotency_key = uuid4()

        first_transfer = make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "1000.00",
            "UPI",
            idempotency_key=idempotency_key,
        )

        second_transfer = make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "1000.00",
            "UPI",
            idempotency_key=idempotency_key,
        )

        self.account.refresh_from_db()

        self.assertEqual(
            first_transfer.id,
            second_transfer.id,
        )

        self.assertEqual(
            self.account.balance,
            Decimal("99000.00"),
        )

        self.assertEqual(
            Transfer.objects.count(),
            1,
        )

        self.assertEqual(
            LedgerEntry.objects.filter(
                transfer=first_transfer
            ).count(),
            2,
        )

    # =================================================
    # 6. SAME KEY WITH DIFFERENT AMOUNT
    # =================================================

    def test_same_idempotency_key_with_different_amount_rejected(self):

        idempotency_key = uuid4()

        make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "1000.00",
            "UPI",
            idempotency_key=idempotency_key,
        )

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "2000.00",
                "UPI",
                idempotency_key=idempotency_key,
            )

        self.account.refresh_from_db()

        self.assertEqual(
            self.account.balance,
            Decimal("99000.00"),
        )

        self.assertEqual(
            Transfer.objects.count(),
            1,
        )

    # =================================================
    # 7. NEGATIVE AMOUNT REJECTION
    # =================================================

    def test_negative_amount_rejected(self):

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "-500",
                "UPI",
            )

        self.assertEqual(
            Transfer.objects.count(),
            0,
        )

    # =================================================
    # 8. INVALID PAYMENT RAIL
    # =================================================

    def test_invalid_payment_rail_rejected(self):

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "1000",
                "INVALID",
            )

        self.assertEqual(
            Transfer.objects.count(),
            0,
        )

    # =================================================
    # 9. DECIMAL PRECISION VALIDATION
    # =================================================

    def test_more_than_two_decimal_places_rejected(self):

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "100.123",
                "UPI",
            )

        self.assertEqual(
            Transfer.objects.count(),
            0,
        )

    # =================================================
    # 10. RTGS MINIMUM AMOUNT VALIDATION
    # =================================================

    def test_rtgs_below_minimum_amount_rejected(self):

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "100000",
                "RTGS",
            )

        self.assertEqual(
            Transfer.objects.count(),
            0,
        )

    # =================================================
    # 11. UNAUTHORIZED BENEFICIARY VALIDATION
    # =================================================

    def test_other_users_beneficiary_rejected(self):

        other_user = User.objects.create_user(
            username="otherbankuser",
            password="Test@12345",
        )

        other_beneficiary = Beneficiary.objects.create(
            user=other_user,
            name="Other Beneficiary",
            account_number="123456789012",
            ifsc_code="SBIN0001234",
            upi_id="other@upi",
        )

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                other_beneficiary.id,
                "1000",
                "UPI",
            )

        self.assertEqual(
            Transfer.objects.count(),
            0,
        )

        self.account.refresh_from_db()

        self.assertEqual(
            self.account.balance,
            Decimal("100000.00"),
        )

    # =================================================
    # 12. DAILY AMOUNT LIMIT
    # =================================================

    def test_daily_amount_limit_rejected(self):

        self.account.balance = Decimal("200000.00")

        self.account.save(
            update_fields=["balance"]
        )

        for _ in range(9):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "10000.00",
                "UPI",
            )

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "15000.00",
                "UPI",
            )

        self.account.refresh_from_db()

        self.assertEqual(
            self.account.balance,
            Decimal("110000.00"),
        )

        self.assertEqual(
            Transfer.objects.filter(
                status="SUCCESS"
            ).count(),
            9,
        )

    # =================================================
    # 13. DAILY TRANSACTION COUNT LIMIT
    # =================================================

    def test_daily_transaction_limit_rejected(self):

        for _ in range(10):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "1000.00",
                "UPI",
            )

        with self.assertRaises(ValueError):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "1000.00",
                "UPI",
            )

        self.assertEqual(
            Transfer.objects.filter(
                status="SUCCESS"
            ).count(),
            10,
        )

    # =================================================
    # 14. DAILY LIMIT RESET ON NEXT DAY
    # =================================================

    def test_daily_limit_resets_next_day(self):

        first_transfer = make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "1000.00",
            "UPI",
        )

        previous_day = timezone.now() - timedelta(days=2)

        Transfer.objects.filter(
            id=first_transfer.id
        ).update(
            created_at=previous_day
        )

        second_transfer = make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "1000.00",
            "UPI",
        )

        self.assertEqual(
            first_transfer.status,
            "SUCCESS",
        )

        self.assertEqual(
            second_transfer.status,
            "SUCCESS",
        )

        self.assertEqual(
            Transfer.objects.filter(
                status="SUCCESS",
                created_at__date=timezone.localdate(),
            ).count(),
            1,
        )

    # =================================================
    # 15. FLAGGED TRANSACTIONS EXCLUDED FROM DAILY LIMIT
    # =================================================

    def test_flagged_transaction_not_counted_in_daily_limit(self):

        flagged_transfer = make_transfer(
            self.user,
            self.account.account_number,
            self.beneficiary.id,
            "75000.00",
            "NEFT",
        )

        self.assertEqual(
            flagged_transfer.status,
            "FLAGGED",
        )

        for _ in range(10):

            make_transfer(
                self.user,
                self.account.account_number,
                self.beneficiary.id,
                "1000.00",
                "UPI",
            )

        self.assertEqual(
            Transfer.objects.filter(
                status="SUCCESS"
            ).count(),
            10,
        )

        self.assertEqual(
            Transfer.objects.filter(
                status="FLAGGED"
            ).count(),
            1,
        )

        self.account.refresh_from_db()

        self.assertEqual(
            self.account.balance,
            Decimal("90000.00"),
        )