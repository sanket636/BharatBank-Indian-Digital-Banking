from decimal import Decimal, InvalidOperation
from uuid import UUID

from django.db import transaction, IntegrityError
from django.db.models import Sum, Count
from django.utils import timezone
from django.utils.crypto import get_random_string

from .models import (
    BankAccount,
    Beneficiary,
    Transfer,
    LedgerEntry,
)


# =====================================================
# BANKING CONFIGURATION
# =====================================================

DAILY_AMOUNT_LIMIT = Decimal("100000.00")

DAILY_TRANSACTION_LIMIT = 10

MAX_TRANSFER_AMOUNT = Decimal("999999999999.99")

MIN_RTGS_AMOUNT = Decimal("200000.00")

MAX_NOTE_LENGTH = 140

SUPPORTED_RAILS = {
    "UPI",
    "IMPS",
    "NEFT",
    "RTGS",
}


# =====================================================
# FRAUD DETECTION ENGINE
# =====================================================

def fraud_assessment(amount, rail, beneficiary):

    score = 0
    reasons = []

    if amount >= Decimal("25000.00"):

        score += 35
        reasons.append("High-value transfer")

    if amount >= Decimal("75000.00"):

        score += 25
        reasons.append("Very high amount")

    if rail == "UPI" and amount >= Decimal("10000.00"):

        score += 15
        reasons.append("Unusually large UPI amount")

    if rail == "UPI" and not beneficiary.upi_id:

        score += 10
        reasons.append("UPI ID not provided")

    if rail in {"IMPS", "NEFT"} and amount >= Decimal("100000.00"):

        score += 15
        reasons.append("Large bank transfer")

    score = min(score, 100)

    reason = (
        ", ".join(reasons)
        if reasons
        else "No demo risk rules triggered"
    )

    return score, reason


# =====================================================
# IDEMPOTENCY REQUEST COMPARISON
# =====================================================

def is_same_request(
    existing,
    user,
    account,
    beneficiary_id,
    amount,
    rail,
    note,
):

    return (
        existing.sender_id == user.id
        and existing.from_account_id == account.id
        and existing.beneficiary_id == beneficiary_id
        and existing.amount == amount
        and existing.rail == rail
        and existing.note == note
    )


# =====================================================
# DAILY TRANSFER LIMIT VALIDATION
# =====================================================

def validate_daily_limit(account, amount):

    today = timezone.localdate()

    daily_stats = Transfer.objects.filter(
        from_account=account,
        status="SUCCESS",
        created_at__date=today,
    ).aggregate(
        total_amount=Sum("amount"),
        total_count=Count("id"),
    )

    daily_total = (
        daily_stats["total_amount"]
        or Decimal("0.00")
    )

    daily_count = daily_stats["total_count"]

    # ---------------------------------------------
    # DAILY TRANSACTION COUNT LIMIT
    # ---------------------------------------------

    if daily_count >= DAILY_TRANSACTION_LIMIT:

        raise ValueError(
            "Daily transaction limit of 10 reached."
        )

    # ---------------------------------------------
    # DAILY AMOUNT LIMIT
    # ---------------------------------------------

    if daily_total + amount > DAILY_AMOUNT_LIMIT:

        raise ValueError(
            "Daily transfer limit of INR 100000 exceeded."
        )


# =====================================================
# TRANSACTION REFERENCE GENERATOR
# =====================================================

def generate_transaction_reference():

    return "BB" + get_random_string(
        16,
        allowed_chars="ABCDEFGHJKLMNPQRSTUVWXYZ23456789",
    )


# =====================================================
# MONEY TRANSFER SERVICE
# =====================================================

@transaction.atomic
def make_transfer(
    user,
    account_number,
    beneficiary_id,
    amount,
    rail,
    note="",
    idempotency_key=None,
):

    # =================================================
    # 1. AMOUNT VALIDATION
    # =================================================

    try:

        amount = Decimal(str(amount))

    except (
        InvalidOperation,
        TypeError,
        ValueError,
    ):

        raise ValueError(
            "Invalid transfer amount."
        )

    if not amount.is_finite():

        raise ValueError(
            "Invalid transfer amount."
        )

    if amount <= 0:

        raise ValueError(
            "Transfer amount must be greater than zero."
        )

    if amount.as_tuple().exponent < -2:

        raise ValueError(
            "Maximum two decimal places are allowed."
        )

    if amount > MAX_TRANSFER_AMOUNT:

        raise ValueError(
            "Transfer amount exceeds the allowed limit."
        )

    amount = amount.quantize(
        Decimal("0.01")
    )

    # =================================================
    # 2. PAYMENT RAIL VALIDATION
    # =================================================

    rail = str(rail).strip().upper()

    if rail not in SUPPORTED_RAILS:

        raise ValueError(
            "Unsupported transfer method."
        )

    # =================================================
    # 3. NOTE VALIDATION
    # =================================================

    note = str(note or "").strip()

    if len(note) > MAX_NOTE_LENGTH:

        note = note[:MAX_NOTE_LENGTH]

    # =================================================
    # 4. IDEMPOTENCY KEY VALIDATION
    # =================================================

    if idempotency_key is not None:

        try:

            idempotency_key = UUID(
                str(idempotency_key)
            )

        except (
            ValueError,
            TypeError,
            AttributeError,
        ):

            raise ValueError(
                "Invalid idempotency key."
            )

    # =================================================
    # 5. ACCOUNT LOCKING AND OWNERSHIP
    # =================================================

    try:

        account = BankAccount.objects.select_for_update().get(
            user=user,
            account_number=account_number,
            is_active=True,
        )

    except BankAccount.DoesNotExist:

        raise ValueError(
            "Active bank account not found."
        )

    # =================================================
    # 6. IDEMPOTENCY CHECK
    # =================================================

    if idempotency_key is not None:

        existing = Transfer.objects.filter(
            idempotency_key=idempotency_key
        ).first()

        if existing:

            if not is_same_request(
                existing,
                user,
                account,
                beneficiary_id,
                amount,
                rail,
                note,
            ):

                raise ValueError(
                    "Idempotency key already used with "
                    "different transaction details."
                )

            return existing

    # =================================================
    # 7. BENEFICIARY OWNERSHIP VALIDATION
    # =================================================

    try:

        beneficiary = Beneficiary.objects.get(
            user=user,
            id=beneficiary_id,
        )

    except Beneficiary.DoesNotExist:

        raise ValueError(
            "Beneficiary not found or unauthorized."
        )

    # =================================================
    # 8. RTGS VALIDATION
    # =================================================

    if rail == "RTGS" and amount < MIN_RTGS_AMOUNT:

        raise ValueError(
            "RTGS transfers must be at least INR 200000."
        )

    # =================================================
    # 9. FRAUD DETECTION
    # =================================================

    risk, reason = fraud_assessment(
        amount,
        rail,
        beneficiary,
    )

    transfer_status = (
        "FLAGGED"
        if risk >= 60
        else "SUCCESS"
    )

    # =================================================
    # 10. BALANCE VALIDATION
    # =================================================

    if account.balance < amount:

        raise ValueError(
            "Insufficient available balance."
        )

    # =================================================
    # 11. DAILY LIMIT VALIDATION
    # =================================================

    if transfer_status == "SUCCESS":

        validate_daily_limit(
            account,
            amount,
        )

    # =================================================
    # 12. TRANSACTION REFERENCE GENERATION
    # =================================================

    reference = generate_transaction_reference()

    # =================================================
    # 13. CREATE TRANSFER
    # =================================================

    try:

        with transaction.atomic():

            transfer = Transfer.objects.create(

                reference=reference,

                sender=user,

                from_account=account,

                beneficiary=beneficiary,

                amount=amount,

                rail=rail,

                note=note,

                status=transfer_status,

                risk_score=risk,

                risk_reason=reason,

                idempotency_key=idempotency_key,
            )

    except IntegrityError:

        if idempotency_key is None:
            raise

        existing = Transfer.objects.filter(
            idempotency_key=idempotency_key
        ).first()

        if existing:

            if is_same_request(
                existing,
                user,
                account,
                beneficiary_id,
                amount,
                rail,
                note,
            ):

                return existing

            raise ValueError(
                "Idempotency key already used with "
                "different transaction details."
            )

        raise

    # =================================================
    # 14. FLAGGED TRANSACTION HANDLING
    # =================================================

    if transfer_status == "FLAGGED":

        return transfer

    # =================================================
    # 15. DEBIT SENDER ACCOUNT
    # =================================================

    account.balance -= amount

    account.save(
        update_fields=[
            "balance"
        ]
    )

    # =================================================
    # 16. DEBIT LEDGER ENTRY
    # =================================================

    LedgerEntry.objects.create(

        transfer=transfer,

        account_number=account.account_number,

        direction="DEBIT",

        amount=amount,
    )

    # =================================================
    # 17. BENEFICIARY CREDIT LEDGER ENTRY
    # =================================================

    LedgerEntry.objects.create(

        transfer=transfer,

        account_number=beneficiary.account_number,

        direction="CREDIT",

        amount=amount,
    )

    # =================================================
    # 18. RETURN TRANSFER
    # =================================================

    return transfer