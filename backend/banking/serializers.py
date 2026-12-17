from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from rest_framework import serializers

from .models import (
    BankAccount,
    Beneficiary,
    Transfer,
)


# =====================================================
# USER REGISTRATION SERIALIZER
# =====================================================

class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8,
        required=True,
        trim_whitespace=False,
        style={"input_type": "password"}
    )

    first_name = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=150
    )

    email = serializers.EmailField(
        required=False,
        allow_blank=True
    )

    class Meta:

        model = User

        fields = [
            "username",
            "first_name",
            "email",
            "password",
        ]

    # ---------------------------------------------
    # USERNAME VALIDATION
    # ---------------------------------------------

    def validate_username(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Username cannot be empty."
            )

        if User.objects.filter(
            username__iexact=value
        ).exists():

            raise serializers.ValidationError(
                "This username is already registered."
            )

        return value

    # ---------------------------------------------
    # EMAIL VALIDATION
    # ---------------------------------------------

    def validate_email(self, value):

        value = value.strip().lower()

        if value and User.objects.filter(
            email__iexact=value
        ).exists():

            raise serializers.ValidationError(
                "This email is already registered."
            )

        return value

    # ---------------------------------------------
    # PASSWORD VALIDATION
    # ---------------------------------------------

    def validate_password(self, value):

        validate_password(value)

        return value

    # ---------------------------------------------
    # CREATE USER AND BANK ACCOUNT
    # ---------------------------------------------

    @transaction.atomic
    def create(self, validated_data):

        password = validated_data.pop("password")

        user = User(
            **validated_data
        )

        user.set_password(password)

        user.save()

        BankAccount.objects.create(
            user=user,
            balance="50000.00"
        )

        return user


# =====================================================
# BANK ACCOUNT SERIALIZER
# =====================================================

class AccountSerializer(serializers.ModelSerializer):

    class Meta:

        model = BankAccount

        fields = [
            "account_number",
            "account_type",
            "ifsc_code",
            "balance",
            "currency",
            "is_active",
            "created_at",
        ]

        read_only_fields = fields


# =====================================================
# BENEFICIARY SERIALIZER
# =====================================================

class BeneficiarySerializer(serializers.ModelSerializer):

    class Meta:

        model = Beneficiary

        fields = [
            "id",
            "name",
            "account_number",
            "ifsc_code",
            "upi_id",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]

    # ---------------------------------------------
    # BENEFICIARY NAME VALIDATION
    # ---------------------------------------------

    def validate_name(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Beneficiary name is required."
            )

        return value

    # ---------------------------------------------
    # ACCOUNT NUMBER VALIDATION
    # ---------------------------------------------

    def validate_account_number(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Beneficiary account number is required."
            )

        return value

    # ---------------------------------------------
    # IFSC VALIDATION
    # ---------------------------------------------

    def validate_ifsc_code(self, value):

        value = value.strip().upper()

        if not value:
            raise serializers.ValidationError(
                "IFSC code is required."
            )

        if len(value) != 11:
            raise serializers.ValidationError(
                "IFSC code must contain exactly 11 characters."
            )

        if not value[:4].isalpha() or value[4] != "0":
            raise serializers.ValidationError(
                "Invalid IFSC code format."
            )

        return value

    # ---------------------------------------------
    # UPI VALIDATION
    # ---------------------------------------------

    def validate_upi_id(self, value):

        if value is None:
            return value

        value = value.strip()

        return value or None


# =====================================================
# TRANSFER SERIALIZER
# =====================================================

class TransferSerializer(serializers.ModelSerializer):

    beneficiary_name = serializers.CharField(
        source="beneficiary.name",
        read_only=True
    )

    class Meta:

        model = Transfer

        fields = [
            "id",
            "reference",
            "beneficiary_name",
            "amount",
            "rail",
            "note",
            "status",
            "risk_score",
            "risk_reason",
            "created_at",
        ]

        read_only_fields = fields