import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone


# =====================================================
# BANK ACCOUNT NUMBER GENERATOR
# =====================================================

def account_number():

    return "BB" + "".join(
        secrets.choice("0123456789")
        for _ in range(14)
    )


# =====================================================
# BANK ACCOUNT MODEL
# =====================================================

class BankAccount(models.Model):

    ACCOUNT_TYPES = [
        ("SAVINGS", "Savings"),
        ("CURRENT", "Current"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bank_accounts"
    )

    account_number = models.CharField(
        max_length=16,
        unique=True,
        default=account_number
    )

    account_type = models.CharField(
        max_length=10,
        choices=ACCOUNT_TYPES,
        default="SAVINGS"
    )

    ifsc_code = models.CharField(
        max_length=11,
        default="BHRT0000001"
    )

    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=50000
    )

    currency = models.CharField(
        max_length=3,
        default="INR"
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return self.account_number


# =====================================================
# BENEFICIARY MODEL
# =====================================================

class Beneficiary(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="beneficiaries"
    )

    name = models.CharField(
        max_length=100
    )

    account_number = models.CharField(
        max_length=34
    )

    ifsc_code = models.CharField(
        max_length=11
    )

    upi_id = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return (
            f"{self.name} "
            f"({self.account_number})"
        )


# =====================================================
# MONEY TRANSFER MODEL
# =====================================================

class Transfer(models.Model):

    # Supported payment methods

    RAILS = [
        ("UPI", "UPI"),
        ("IMPS", "IMPS"),
        ("NEFT", "NEFT"),
        ("RTGS", "RTGS"),
    ]

    # Supported transaction statuses

    STATUSES = [
        ("SUCCESS", "Success"),
        ("FLAGGED", "Flagged"),
    ]

    reference = models.CharField(
        max_length=24,
        unique=True
    )

    # Prevent duplicate transfer requests

    idempotency_key = models.UUIDField(
        null=True,
        blank=True,
        unique=True,
        editable=False
    )

    # Transaction sender

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="sent_transfers"
    )

    # Source bank account

    from_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name="outgoing"
    )

    # Receiver beneficiary

    beneficiary = models.ForeignKey(
        Beneficiary,
        on_delete=models.PROTECT,
        related_name="transfers"
    )

    # Transaction amount

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    # Payment method

    rail = models.CharField(
        max_length=5,
        choices=RAILS
    )

    # Transaction description

    note = models.CharField(
        max_length=140,
        blank=True
    )

    # Transaction status

    status = models.CharField(
        max_length=10,
        choices=STATUSES,
        default="SUCCESS"
    )

    # Fraud detection information

    risk_score = models.PositiveSmallIntegerField(
        default=0
    )

    risk_reason = models.CharField(
        max_length=255,
        blank=True
    )

    # Transaction timestamp

    created_at = models.DateTimeField(
        default=timezone.now
    )

    class Meta:

        ordering = [
            "-created_at"
        ]

    def __str__(self):

        return (
            f"{self.reference} - "
            f"{self.status}"
        )


# =====================================================
# DOUBLE-ENTRY LEDGER MODEL
# =====================================================

class LedgerEntry(models.Model):

    DIRECTIONS = [
        ("DEBIT", "Debit"),
        ("CREDIT", "Credit"),
    ]

    # Related transaction

    transfer = models.ForeignKey(
        Transfer,
        on_delete=models.PROTECT,
        related_name="ledger_entries"
    )

    # Account involved in ledger entry

    account_number = models.CharField(
        max_length=34
    )

    # Debit or Credit

    direction = models.CharField(
        max_length=6,
        choices=DIRECTIONS
    )

    # Ledger amount

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    # Entry timestamp

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = [
            "created_at"
        ]

    def __str__(self):

        return (
            f"{self.account_number} - "
            f"{self.direction} - "
            f"{self.amount}"
        )