from django.contrib import admin

from .models import (
    BankAccount,
    Beneficiary,
    Transfer,
    LedgerEntry,
)


# =====================================================
# BANK ACCOUNT ADMIN
# =====================================================

@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):

    list_display = (
        "account_number",
        "user",
        "account_type",
        "balance",
        "currency",
        "is_active",
        "created_at",
    )

    list_filter = (
        "account_type",
        "currency",
        "is_active",
    )

    search_fields = (
        "account_number",
        "user__username",
    )

    readonly_fields = (
        "account_number",
        "created_at",
    )


# =====================================================
# BENEFICIARY ADMIN
# =====================================================

@admin.register(Beneficiary)
class BeneficiaryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "user",
        "account_number",
        "ifsc_code",
        "upi_id",
        "created_at",
    )

    search_fields = (
        "name",
        "account_number",
        "user__username",
    )

    list_filter = (
        "created_at",
    )

    readonly_fields = (
        "created_at",
    )


# =====================================================
# TRANSFER ADMIN
# =====================================================

@admin.register(Transfer)
class TransferAdmin(admin.ModelAdmin):

    list_display = (
        "reference",
        "sender",
        "from_account",
        "beneficiary",
        "amount",
        "rail",
        "status",
        "risk_score",
        "created_at",
    )

    list_filter = (
        "rail",
        "status",
        "created_at",
    )

    search_fields = (
        "reference",
        "sender__username",
        "from_account__account_number",
        "beneficiary__name",
    )

    readonly_fields = (
        "reference",
        "idempotency_key",
        "risk_score",
        "risk_reason",
        "created_at",
    )

    date_hierarchy = "created_at"


# =====================================================
# LEDGER ENTRY ADMIN
# =====================================================

@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):

    list_display = (
        "transfer",
        "account_number",
        "direction",
        "amount",
        "created_at",
    )

    list_filter = (
        "direction",
        "created_at",
    )

    search_fields = (
        "account_number",
        "transfer__reference",
    )

    readonly_fields = (
        "transfer",
        "account_number",
        "direction",
        "amount",
        "created_at",
    )

    date_hierarchy = "created_at"