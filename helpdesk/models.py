from django.conf import settings
from django.db import models
from django.utils import timezone

DEFAULT_PASSWORD = "kwale2026"


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Profile(models.Model):
    """Extends Django's built-in User with the role and department
    fields used throughout the system (county employee, ICT
    technician, or ICT administrator), matching the ERD in Section
    4.13 of the project documentation."""

    ROLE_EMPLOYEE = "employee"
    ROLE_TECHNICIAN = "technician"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [
        (ROLE_EMPLOYEE, "County Employee"),
        (ROLE_TECHNICIAN, "ICT Technician"),
        (ROLE_ADMIN, "ICT Administrator"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_EMPLOYEE)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="staff")
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)
    must_change_password = models.BooleanField(
        default=False,
        help_text="Set when an administrator registers this account with the default password; "
                  "cleared once the member sets their own password.",
    )

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    @property
    def is_employee(self):
        return self.role == self.ROLE_EMPLOYEE

    @property
    def is_technician(self):
        return self.role == self.ROLE_TECHNICIAN

    @property
    def is_admin_role(self):
        return self.role == self.ROLE_ADMIN

    @property
    def initials(self):
        first = (self.user.first_name or self.user.username)[:1]
        last = (self.user.last_name or "")[:1]
        return (first + last).upper()


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Ticket(models.Model):
    PRIORITY_CRITICAL = "Critical"
    PRIORITY_HIGH = "High"
    PRIORITY_MEDIUM = "Medium"
    PRIORITY_LOW = "Low"
    PRIORITY_CHOICES = [
        (PRIORITY_CRITICAL, "Critical"),
        (PRIORITY_HIGH, "High"),
        (PRIORITY_MEDIUM, "Medium"),
        (PRIORITY_LOW, "Low"),
    ]

    STATUS_NEW = "New"
    STATUS_ASSIGNED = "Assigned"
    STATUS_IN_PROGRESS = "In Progress"
    STATUS_RESOLVED = "Resolved"
    STATUS_CLOSED = "Closed"
    STATUS_CHOICES = [
        (STATUS_NEW, "New"),
        (STATUS_ASSIGNED, "Assigned"),
        (STATUS_IN_PROGRESS, "In Progress"),
        (STATUS_RESOLVED, "Resolved"),
        (STATUS_CLOSED, "Closed"),
    ]

    ref = models.CharField(max_length=20, unique=True, editable=False)
    subject = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="tickets")
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default=PRIORITY_MEDIUM)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_NEW)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets_created")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="tickets")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="tickets_assigned"
    )
    attachment = models.FileField(upload_to="ticket_attachments/", null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ref} — {self.subject}"

    def save(self, *args, **kwargs):
        if not self.ref:
            self.ref = self._generate_ref()
        super().save(*args, **kwargs)

    def _generate_ref(self):
        last = Ticket.objects.order_by("-id").first()
        next_id = (last.id + 1) if last else 1
        # start numbering at 843 to match the documentation's sample data
        return f"KWL-ICT-{next_id + 842:05d}"

    def mark_resolved(self):
        self.status = self.STATUS_RESOLVED
        self.resolved_at = timezone.now()
        self.save(update_fields=["status", "resolved_at", "updated_at"])

    @property
    def resolution_hours(self):
        if self.resolved_at:
            return round((self.resolved_at - self.created_at).total_seconds() / 3600, 1)
        return None

    @property
    def priority_rank(self):
        return {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}.get(self.priority, 4)


class Comment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Comment on {self.ticket.ref} by {self.author}"


class AuditLog(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="audit_entries")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.ticket.ref}: {self.action}"
