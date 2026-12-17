from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from banking.models import Beneficiary

class Command(BaseCommand):
    help = "Create a demo beneficiary for a user."
    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
    def handle(self, *args, **options):
        user = User.objects.get(username=options["username"])
        obj, created = Beneficiary.objects.get_or_create(
            user=user, account_number="DEMO0000000001",
            defaults={"name": "Demo Beneficiary", "ifsc_code": "DEMO0000001", "upi_id": "demo@upi"}
        )
        self.stdout.write(self.style.SUCCESS("Demo beneficiary created." if created else "Demo beneficiary already exists."))
