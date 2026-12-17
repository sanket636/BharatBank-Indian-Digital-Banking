from uuid import UUID
from decimal import Decimal

from django.db.models import Sum
from django.contrib.auth.models import User

from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import BankAccount, Beneficiary, Transfer
from .serializers import (
    RegisterSerializer,
    AccountSerializer,
    BeneficiarySerializer,
    TransferSerializer,
)
from .services import make_transfer


# =====================================================
# USER REGISTRATION
# =====================================================

class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer

    permission_classes = [
        permissions.AllowAny
    ]


# =====================================================
# BANK ACCOUNT LIST
# =====================================================

class AccountListView(generics.ListAPIView):

    serializer_class = AccountSerializer

    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        return BankAccount.objects.filter(
            user=self.request.user
        )


# =====================================================
# BENEFICIARY LIST AND CREATE
# =====================================================

class BeneficiaryListCreateView(generics.ListCreateAPIView):

    serializer_class = BeneficiarySerializer

    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        return Beneficiary.objects.filter(
            user=self.request.user
        )

    def perform_create(self, serializer):

        serializer.save(
            user=self.request.user
        )


# =====================================================
# TRANSACTION HISTORY
# =====================================================

class TransactionListView(generics.ListAPIView):

    serializer_class = TransferSerializer

    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        return Transfer.objects.filter(
            sender=self.request.user
        ).select_related(
            "beneficiary",
            "from_account"
        ).order_by("-created_at")


# =====================================================
# MONEY TRANSFER
# =====================================================

class TransferCreateView(APIView):

    permission_classes = [
        permissions.IsAuthenticated
    ]

    def post(self, request):

        data = request.data

        # ---------------------------------------------
        # REQUIRED FIELD VALIDATION
        # ---------------------------------------------

        required_fields = [
            "from_account",
            "beneficiary_id",
            "amount",
            "rail",
        ]

        missing_fields = [
            field
            for field in required_fields
            if field not in data or data[field] is None or data[field] == ""
        ]

        if missing_fields:

            return Response(
                {
                    "error": (
                        "Missing fields: "
                        + ", ".join(missing_fields)
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ---------------------------------------------
        # IDEMPOTENCY KEY VALIDATION
        # ---------------------------------------------

        raw_key = request.headers.get(
            "Idempotency-Key"
        )

        if not raw_key:

            return Response(
                {
                    "error": "Idempotency-Key header is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            idempotency_key = UUID(raw_key)

        except (ValueError, TypeError, AttributeError):

            return Response(
                {
                    "error": (
                        "Invalid Idempotency-Key. "
                        "A valid UUID is required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ---------------------------------------------
        # PAYMENT RAIL VALIDATION
        # ---------------------------------------------

        rail = str(data["rail"]).strip().upper()

        allowed_rails = {
            "UPI",
            "IMPS",
            "NEFT",
            "RTGS",
        }

        if rail not in allowed_rails:

            return Response(
                {
                    "error": "Unsupported transfer rail."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ---------------------------------------------
        # ACCOUNT NUMBER VALIDATION
        # ---------------------------------------------

        account_number = str(
            data["from_account"]
        ).strip()

        if not account_number:

            return Response(
                {
                    "error": "Account number is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ---------------------------------------------
        # BENEFICIARY ID VALIDATION
        # ---------------------------------------------

        try:

            beneficiary_id = int(
                data["beneficiary_id"]
            )

            if beneficiary_id <= 0:
                raise ValueError

        except (ValueError, TypeError):

            return Response(
                {
                    "error": "Invalid beneficiary ID."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ---------------------------------------------
        # TRANSFER EXECUTION
        # ---------------------------------------------

        try:

            transfer = make_transfer(

                user=request.user,

                account_number=account_number,

                beneficiary_id=beneficiary_id,

                amount=data["amount"],

                rail=rail,

                note=str(
                    data.get("note") or ""
                )[:140],

                idempotency_key=idempotency_key,
            )

        except (
            ValueError,
            TypeError,
            BankAccount.DoesNotExist,
            Beneficiary.DoesNotExist,
        ) as exc:

            return Response(
                {
                    "error": str(exc)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ---------------------------------------------
        # SUCCESS RESPONSE
        # ---------------------------------------------

        return Response(

            TransferSerializer(transfer).data,

            status=status.HTTP_201_CREATED
        )


# =====================================================
# CUSTOMER DASHBOARD
# =====================================================

class DashboardView(APIView):

    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get(self, request):

        user = request.user

        # ---------------------------------------------
        # CUSTOMER ACCOUNTS
        # ---------------------------------------------

        accounts = BankAccount.objects.filter(
            user=user
        )

        # ---------------------------------------------
        # CUSTOMER TRANSACTIONS
        # ---------------------------------------------

        transfers = Transfer.objects.filter(
            sender=user
        )

        # ---------------------------------------------
        # TOTAL SUCCESSFUL TRANSFERS
        # ---------------------------------------------

        total_sent = transfers.filter(
            status="SUCCESS"
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        # ---------------------------------------------
        # DASHBOARD RESPONSE
        # ---------------------------------------------

        return Response({

            "customer_name": (
                user.first_name or user.username
            ),

            "accounts": AccountSerializer(
                accounts,
                many=True
            ).data,

            "account_count": accounts.count(),

            "transaction_count": transfers.count(),

            "total_sent": str(total_sent),

            "flagged_count": transfers.filter(
                status="FLAGGED"
            ).count(),

        })