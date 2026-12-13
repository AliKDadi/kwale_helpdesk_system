from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from helpdesk.models import Category, Comment, Department, Profile, Ticket


class Command(BaseCommand):
    help = "Seeds the database with demo departments, categories, users, and sample tickets."

    def handle(self, *args, **options):
        self.stdout.write("Seeding demo data...")

        # ---- departments ----
        dept_names = ["Finance & Economic Planning", "Public Works & Infrastructure", "Trade & Investment", "ICT Department"]
        depts = {}
        for name in dept_names:
            d, _ = Department.objects.get_or_create(name=name)
            depts[name] = d

        # ---- categories ----
        cat_defs = [
            ("Hardware", "Computer, printer, or peripheral malfunction"),
            ("Network", "No internet/intranet connectivity, slow network"),
            ("Software", "Application errors, installation requests"),
            ("Account", "Password resets, account lockouts"),
        ]
        cats = {}
        for name, desc in cat_defs:
            c, _ = Category.objects.get_or_create(name=name, defaults={"description": desc})
            cats[name] = c

        # ---- users ----
        def make_user(username, first, last, role, dept_name, is_staff=False, is_superuser=False):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first, "last_name": last, "email": f"{username}@kwale.go.ke",
                          "is_staff": is_staff, "is_superuser": is_superuser},
            )
            if created:
                user.set_password("kwale2026")
                user.save()
            Profile.objects.get_or_create(user=user, defaults={"role": role, "department": depts.get(dept_name)})
            return user

        amina = make_user("amina", "Amina", "Said", "employee", "Finance & Economic Planning")
        peter = make_user("peter", "Peter", "Nyaga", "employee", "Public Works & Infrastructure")
        fatuma = make_user("fatuma", "Fatuma", "Bakari", "employee", "Trade & Investment")
        james = make_user("james", "James", "Mwangi", "technician", "ICT Department")
        grace = make_user("grace", "Grace", "Wanjiru", "technician", "ICT Department")
        david = make_user("david", "David", "Ochieng", "admin", "ICT Department", is_staff=True, is_superuser=True)

        # ---- sample tickets ----
        now = timezone.now()

        def hrs_ago(h):
            return now - timedelta(hours=h)

        if not Ticket.objects.exists():
            t1 = Ticket.objects.create(
                subject="New starter account setup",
                description="Please create a network account and email for the new intern joining Trade & Investment on Monday.",
                category=cats["Account"], priority="Low", status="Resolved",
                created_by=fatuma, department=depts["Trade & Investment"], assigned_to=grace,
            )
            Ticket.objects.filter(pk=t1.pk).update(created_at=hrs_ago(96), updated_at=hrs_ago(70), resolved_at=hrs_ago(70))
            Comment.objects.create(ticket=t1, author=grace, text="Account created and credentials sent via internal memo.")

            t2 = Ticket.objects.create(
                subject="Excel crashing when opening budget file",
                description="Excel closes immediately when I try to open the FY2026 budget workbook shared on the drive.",
                category=cats["Software"], priority="Medium", status="Assigned",
                created_by=amina, department=depts["Finance & Economic Planning"], assigned_to=james,
            )
            Ticket.objects.filter(pk=t2.pk).update(created_at=hrs_ago(30), updated_at=hrs_ago(28))

            t3 = Ticket.objects.create(
                subject="VPN connection failing from sub-county office",
                description='Unable to connect to the county VPN from the Msambweni sub-county office since this morning. Error says "connection timed out".',
                category=cats["Network"], priority="Critical", status="In Progress",
                created_by=peter, department=depts["Public Works & Infrastructure"], assigned_to=james,
            )
            Ticket.objects.filter(pk=t3.pk).update(created_at=hrs_ago(6), updated_at=hrs_ago(1))
            Comment.objects.create(ticket=t3, author=james, text="Checking with the ISP on the Msambweni link, appears to be a routing issue on their end.")

            t4 = Ticket.objects.create(
                subject="Printer not responding on 2nd floor",
                description="The office printer on the 2nd floor shows an error light and does not respond to print jobs.",
                category=cats["Hardware"], priority="High", status="New",
                created_by=amina, department=depts["Finance & Economic Planning"],
            )
            Ticket.objects.filter(pk=t4.pk).update(created_at=hrs_ago(2), updated_at=hrs_ago(2))

            t5 = Ticket.objects.create(
                subject="Wi-Fi drops intermittently in Boardroom",
                description="Wi-Fi in the main boardroom keeps disconnecting every 10-15 minutes, disrupting virtual meetings.",
                category=cats["Network"], priority="Medium", status="In Progress",
                created_by=peter, department=depts["Public Works & Infrastructure"], assigned_to=grace,
            )
            Ticket.objects.filter(pk=t5.pk).update(created_at=hrs_ago(50), updated_at=hrs_ago(4))
            Comment.objects.create(ticket=t5, author=grace, text="Replaced the access point firmware; monitoring for further drops.")

        self.stdout.write(self.style.SUCCESS("Demo data seeded."))
        self.stdout.write("")
        self.stdout.write("Demo accounts (password for all: kwale2026):")
        self.stdout.write("  amina  / employee   — Finance & Economic Planning")
        self.stdout.write("  peter  / employee   — Public Works & Infrastructure")
        self.stdout.write("  fatuma / employee   — Trade & Investment")
        self.stdout.write("  james  / technician — ICT Department")
        self.stdout.write("  grace  / technician — ICT Department")
        self.stdout.write("  david  / admin      — ICT Department (also Django superuser)")
