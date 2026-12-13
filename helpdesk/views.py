from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth.views import PasswordChangeView, PasswordResetConfirmView
from django.db.models import Avg, Count, F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone

from .forms import (
    AssignTicketForm, MemberEditForm, ProfileEditForm, RegisterMemberForm,
    SelfRegisterForm, StyledPasswordChangeForm, TicketForm, TicketUpdateForm,
)
from .models import AuditLog, Category, Comment, Department, Profile, Ticket


# ----------------------------------------------------------------
# helpers / access control
# ----------------------------------------------------------------
def _role(user):
    return getattr(getattr(user, "profile", None), "role", None)


def employee_required(view):
    return login_required(user_passes_test(lambda u: _role(u) == "employee")(view))


def technician_required(view):
    return login_required(user_passes_test(lambda u: _role(u) == "technician")(view))


def admin_required(view):
    return login_required(user_passes_test(lambda u: _role(u) == "admin")(view))


def log_action(ticket, actor, action):
    AuditLog.objects.create(ticket=ticket, actor=actor, action=action)


# ----------------------------------------------------------------
# PUBLIC SELF-REGISTRATION (county employees only — not technicians/admins)
# ----------------------------------------------------------------
def self_register(request):
    if request.user.is_authenticated:
        return redirect("dashboard_redirect")

    if request.method == "POST":
        form = SelfRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, f"Welcome, {user.first_name}! Your account has been created.")
            return redirect("dashboard_redirect")
    else:
        form = SelfRegisterForm()
    return render(request, "registration/register.html", {"form": form})


# ----------------------------------------------------------------
# landing / redirect
# ----------------------------------------------------------------
@login_required
def dashboard_redirect(request):
    role = _role(request.user)
    if role == "employee":
        return redirect("employee_new_ticket")
    if role == "technician":
        return redirect("technician_queue")
    if role == "admin":
        return redirect("admin_dashboard")
    messages.error(request, "Your account has no role assigned. Contact the ICT administrator.")
    return redirect("login")


# ----------------------------------------------------------------
# EMPLOYEE (Staff Portal)
# ----------------------------------------------------------------
@employee_required
def employee_new_ticket(request):
    if request.method == "POST":
        form = TicketForm(request.POST, request.FILES)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.created_by = request.user
            ticket.department = request.user.profile.department
            ticket.save()
            log_action(ticket, request.user, "Ticket submitted")
            messages.success(request, f"Ticket {ticket.ref} submitted successfully.")
            return redirect("employee_my_tickets")
    else:
        form = TicketForm()
    return render(request, "helpdesk/staff_new_ticket.html", {"form": form, "active_tab": "new"})


@employee_required
def employee_my_tickets(request):
    tickets = Ticket.objects.filter(created_by=request.user)
    return render(request, "helpdesk/ticket_list.html", {
        "tickets": tickets,
        "title": "My Tickets",
        "subtitle": "Tickets you have submitted, and their current status.",
        "active_tab": "mine",
        "portal": "employee",
    })


# ----------------------------------------------------------------
# TECHNICIAN (Technician Portal)
# ----------------------------------------------------------------
@technician_required
def technician_queue(request):
    tickets = Ticket.objects.filter(assigned_to=request.user).exclude(status__in=["Resolved", "Closed"])
    tickets = sorted(tickets, key=lambda t: t.priority_rank)
    return render(request, "helpdesk/ticket_list.html", {
        "tickets": tickets,
        "title": "My Queue",
        "subtitle": "Tickets currently assigned to you.",
        "active_tab": "queue",
        "portal": "technician",
    })


@technician_required
def technician_open(request):
    tickets = Ticket.objects.exclude(status__in=["Resolved", "Closed"])
    tickets = sorted(tickets, key=lambda t: t.priority_rank)
    return render(request, "helpdesk/ticket_list.html", {
        "tickets": tickets,
        "title": "All Open Tickets",
        "subtitle": "Unassigned and in-progress tickets across the department.",
        "active_tab": "open",
        "portal": "technician",
    })


# ----------------------------------------------------------------
# TICKET DETAIL (shared by all roles, behaviour varies by role)
# ----------------------------------------------------------------
@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    role = _role(request.user)

    can_assign = role == "admin"
    can_act = role == "technician" and ticket.assigned_to_id == request.user.id

    assign_form = AssignTicketForm(initial={"technician": ticket.assigned_to}) if can_assign else None
    update_form = TicketUpdateForm(initial={"status": ticket.status}) if can_act else None

    if request.method == "POST":
        if can_assign and "assign_submit" in request.POST:
            assign_form = AssignTicketForm(request.POST)
            if assign_form.is_valid():
                tech = assign_form.cleaned_data["technician"]
                ticket.assigned_to = tech
                ticket.status = Ticket.STATUS_ASSIGNED if tech else Ticket.STATUS_NEW
                ticket.save()
                log_action(ticket, request.user, f"Assigned to {tech}" if tech else "Unassigned")
                messages.success(request, f"Assigned to {tech}" if tech else "Ticket unassigned.")
                return redirect("ticket_detail", pk=pk)

        elif can_act and "update_submit" in request.POST:
            update_form = TicketUpdateForm(request.POST)
            if update_form.is_valid():
                new_status = update_form.cleaned_data["status"]
                note = update_form.cleaned_data["note"]
                ticket.status = new_status
                if new_status == Ticket.STATUS_RESOLVED and not ticket.resolved_at:
                    ticket.resolved_at = timezone.now()
                if new_status != Ticket.STATUS_RESOLVED:
                    ticket.resolved_at = None
                ticket.save()
                if note:
                    Comment.objects.create(ticket=ticket, author=request.user, text=note)
                log_action(ticket, request.user, f"Status changed to {new_status}")
                messages.success(request, f"Ticket {ticket.ref} updated.")
                return redirect("ticket_detail", pk=pk)

    return render(request, "helpdesk/ticket_detail.html", {
        "ticket": ticket,
        "assign_form": assign_form,
        "update_form": update_form,
        "can_assign": can_assign,
        "can_act": can_act,
    })


# ----------------------------------------------------------------
# ADMINISTRATOR (Admin Dashboard)
# ----------------------------------------------------------------
@admin_required
def admin_dashboard(request):
    tickets = Ticket.objects.all()
    open_count = tickets.exclude(status__in=["Resolved", "Closed"]).count()
    resolved_count = tickets.filter(status__in=["Resolved", "Closed"]).count()
    critical_open = tickets.filter(priority="Critical").exclude(status__in=["Resolved", "Closed"]).count()

    avg_hours = None
    resolved_with_time = tickets.filter(resolved_at__isnull=False)
    if resolved_with_time.exists():
        deltas = [t.resolution_hours for t in resolved_with_time]
        avg_hours = round(sum(deltas) / len(deltas), 1)

    by_category = (
        Category.objects.annotate(total=Count("tickets")).values("name", "total").order_by("name")
    )
    max_cat = max([c["total"] for c in by_category], default=1) or 1

    recent = tickets.order_by("-updated_at")[:5]

    return render(request, "helpdesk/admin_dashboard.html", {
        "open_count": open_count,
        "resolved_count": resolved_count,
        "critical_open": critical_open,
        "avg_hours": avg_hours,
        "by_category": by_category,
        "max_cat": max_cat,
        "recent": recent,
        "active_tab": "dashboard",
    })


@admin_required
def admin_all_tickets(request):
    tickets = Ticket.objects.all()
    return render(request, "helpdesk/ticket_list.html", {
        "tickets": tickets,
        "title": "All Tickets",
        "subtitle": "Every ticket logged in the system. Click a row to assign or review.",
        "active_tab": "all",
        "portal": "admin",
    })


@admin_required
def admin_categories(request):
    return render(request, "helpdesk/categories.html", {"active_tab": "categories"})


# ----------------------------------------------------------------
# MEMBER MANAGEMENT (administrator only)
# ----------------------------------------------------------------
@admin_required
def manage_members(request):
    members = User.objects.select_related("profile", "profile__department").order_by("first_name", "last_name")
    return render(request, "helpdesk/manage_members.html", {"members": members, "active_tab": "members"})


@admin_required
def register_member(request):
    if request.method == "POST":
        form = RegisterMemberForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(
                request,
                f"{user.get_full_name()} registered successfully. "
                f"Username: {user.username} — default password: kwale2026 "
                f"(they'll be asked to change it on first login).",
            )
            return redirect("manage_members")
    else:
        form = RegisterMemberForm()
    return render(request, "helpdesk/register_member.html", {"form": form, "active_tab": "members"})


@admin_required
def edit_member(request, pk):
    member = get_object_or_404(User, pk=pk)
    profile, _ = Profile.objects.get_or_create(user=member)
    if request.method == "POST":
        form = MemberEditForm(request.POST)
        if form.is_valid():
            profile.role = form.cleaned_data["role"]
            profile.department = form.cleaned_data["department"]
            profile.save()
            member.is_active = form.cleaned_data["is_active"]
            member.is_staff = profile.role == Profile.ROLE_ADMIN
            member.save()
            messages.success(request, f"{member.get_full_name()}'s account was updated.")
            return redirect("manage_members")
    else:
        form = MemberEditForm(initial={
            "role": profile.role, "department": profile.department, "is_active": member.is_active,
        })
    return render(request, "helpdesk/edit_member.html", {"form": form, "member": member, "active_tab": "members"})


@admin_required
def reset_member_password(request, pk):
    member = get_object_or_404(User, pk=pk)
    member.set_password("kwale2026")
    member.save()
    profile, _ = Profile.objects.get_or_create(user=member)
    profile.must_change_password = True
    profile.save(update_fields=["must_change_password"])
    messages.success(request, f"{member.get_full_name()}'s password was reset to the default (kwale2026).")
    return redirect("manage_members")


# ----------------------------------------------------------------
# SELF-SERVICE: profile & password (any logged-in member)
# ----------------------------------------------------------------
@login_required
def edit_profile(request):
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, user=request.user, initial={
            "first_name": request.user.first_name, "last_name": request.user.last_name, "email": request.user.email,
        })
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile was updated.")
            return redirect("edit_profile")
    else:
        form = ProfileEditForm(user=request.user, initial={
            "first_name": request.user.first_name, "last_name": request.user.last_name, "email": request.user.email,
        })
    return render(request, "helpdesk/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    forced = getattr(request.user.profile, "must_change_password", False)
    if request.method == "POST":
        form = StyledPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # keep the user logged in
            profile = request.user.profile
            if profile.must_change_password:
                profile.must_change_password = False
                profile.save(update_fields=["must_change_password"])
            messages.success(request, "Your password was changed successfully.")
            return redirect("dashboard_redirect")
    else:
        form = StyledPasswordChangeForm(user=request.user)
    return render(request, "helpdesk/change_password.html", {"form": form, "forced": forced})


# ----------------------------------------------------------------
# PASSWORD RESET (forgot password) — clears must_change_password too
# ----------------------------------------------------------------
class HelpdeskPasswordResetConfirmView(PasswordResetConfirmView):
    """Same as Django's built-in confirm view, but also clears
    must_change_password — resetting your password via email proves
    account ownership just as well as the forced change-password flow."""
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("password_reset_complete")

    def form_valid(self, form):
        response = super().form_valid(form)
        profile = getattr(self.user, "profile", None)
        if profile and profile.must_change_password:
            profile.must_change_password = False
            profile.save(update_fields=["must_change_password"])
        return response
