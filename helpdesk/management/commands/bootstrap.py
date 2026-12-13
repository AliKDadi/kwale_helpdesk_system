from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from helpdesk.models import Category, Department, Profile, DEFAULT_PASSWORD


class Command(BaseCommand):
    help = (
        "Sets up a fresh, production-ready system: default departments and "
        "ticket categories, and ONE default ICT Administrator account. "
        "No demo employees, technicians, or sample tickets are created — "
        "register real members from the Members page once logged in. "
        "Use this instead of seed_demo_data for a real deployment."
    )

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin", help="Username for the default administrator (default: admin)")
        parser.add_argument("--email", default="ict.admin@kwale.go.ke", help="Email for the default administrator")
        parser.add_argument("--first-name", default="ICT", help="First name for the default administrator")
        parser.add_argument("--last-name", default="Administrator", help="Last name for the default administrator")

    def handle(self, *args, **options):
        dept_names = [
            "Finance & Economic Planning", "Public Works & Infrastructure",
            "Trade & Investment", "Health Services", "Education",
            "Agriculture, Livestock & Fisheries", "ICT Department",
        ]
        for name in dept_names:
            Department.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS(f"Ensured {len(dept_names)} departments exist."))

        cat_defs = [
            ("Hardware", "Computer, printer, or peripheral malfunction"),
            ("Network", "No internet/intranet connectivity, slow network"),
            ("Software", "Application errors, installation requests"),
            ("Account", "Password resets, account lockouts"),
        ]
        for name, desc in cat_defs:
            Category.objects.get_or_create(name=name, defaults={"description": desc})
        self.stdout.write(self.style.SUCCESS(f"Ensured {len(cat_defs)} ticket categories exist."))

        username = options["username"]
        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(f"A user named '{username}' already exists — skipping admin creation."))
            return

        ict_dept, _ = Department.objects.get_or_create(name="ICT Department")
        admin_user = User.objects.create_user(
            username=username, email=options["email"], password=DEFAULT_PASSWORD,
            first_name=options["first_name"], last_name=options["last_name"],
            is_staff=True, is_superuser=True,
        )
        Profile.objects.create(
            user=admin_user, role=Profile.ROLE_ADMIN, department=ict_dept, must_change_password=True,
        )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Default administrator account created:"))
        self.stdout.write(f"  Username: {username}")
        self.stdout.write(f"  Password: {DEFAULT_PASSWORD}  (you will be asked to change this on first login)")
        self.stdout.write("")
        self.stdout.write("Log in, then use the Members tab to register real employees and technicians.")
