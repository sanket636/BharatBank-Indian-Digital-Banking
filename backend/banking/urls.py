from django.urls import path

from .views import (
    AccountListView,
    BeneficiaryListCreateView,
    TransactionListView,
    TransferCreateView,
    DashboardView,
)


app_name = "banking"


urlpatterns = [
    # Bank Accounts
    path(
        "accounts/",
        AccountListView.as_view(),
        name="accounts",
    ),

    # Beneficiaries
    path(
        "beneficiaries/",
        BeneficiaryListCreateView.as_view(),
        name="beneficiaries",
    ),

    # Transaction History
    path(
        "transactions/",
        TransactionListView.as_view(),
        name="transactions",
    ),

    # Money Transfers
    path(
        "transfers/",
        TransferCreateView.as_view(),
        name="transfers",
    ),

    # Dashboard
    path(
        "dashboard/",
        DashboardView.as_view(),
        name="dashboard",
    ),
]