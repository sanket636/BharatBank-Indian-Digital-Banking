# Generated initial migration for BharatBank demo banking models.
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models
import banking.models

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="BankAccount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("account_number", models.CharField(default=banking.models.account_number, max_length=16, unique=True)),
                ("account_type", models.CharField(choices=[("SAVINGS", "Savings"), ("CURRENT", "Current")], default="SAVINGS", max_length=10)),
                ("ifsc_code", models.CharField(default="BHRT0000001", max_length=11)),
                ("balance", models.DecimalField(decimal_places=2, default=50000, max_digits=14)),
                ("currency", models.CharField(default="INR", max_length=3)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bank_accounts", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="Beneficiary",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("account_number", models.CharField(max_length=34)),
                ("ifsc_code", models.CharField(max_length=11)),
                ("upi_id", models.CharField(blank=True, max_length=100)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="beneficiaries", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="Transfer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.CharField(max_length=24, unique=True)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=14)),
                ("rail", models.CharField(choices=[("UPI", "UPI"), ("IMPS", "IMPS"), ("NEFT", "NEFT"), ("RTGS", "RTGS")], max_length=5)),
                ("note", models.CharField(blank=True, max_length=140)),
                ("status", models.CharField(choices=[("SUCCESS", "Success"), ("FLAGGED", "Flagged")], default="SUCCESS", max_length=10)),
                ("risk_score", models.PositiveSmallIntegerField(default=0)),
                ("risk_reason", models.CharField(blank=True, max_length=255)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("beneficiary", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transfers", to="banking.beneficiary")),
                ("from_account", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="outgoing", to="banking.bankaccount")),
                ("sender", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sent_transfers", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="LedgerEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("account_number", models.CharField(max_length=34)),
                ("direction", models.CharField(choices=[("DEBIT", "Debit"), ("CREDIT", "Credit")], max_length=6)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=14)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("transfer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ledger_entries", to="banking.transfer")),
            ],
            options={"ordering": ["created_at"]},
        ),
    ]
