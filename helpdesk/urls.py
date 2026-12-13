from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

urlpatterns = [
    path("", views.dashboard_redirect, name="dashboard_redirect"),

    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/register/", views.self_register, name="self_register"),

    # Forgot password
    path(
        "accounts/password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/password_reset.html",
            email_template_name="registration/password_reset_email.html",
            subject_template_name="registration/password_reset_subject.txt",
            success_url=reverse_lazy("password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "accounts/password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"),
        name="password_reset_done",
    ),
    path(
        "accounts/reset/<uidb64>/<token>/",
        views.HelpdeskPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "accounts/reset/done/",
        auth_views.PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"),
        name="password_reset_complete",
    ),

    # Staff Portal
    path("tickets/new/", views.employee_new_ticket, name="employee_new_ticket"),
    path("tickets/mine/", views.employee_my_tickets, name="employee_my_tickets"),

    # Technician Portal
    path("tickets/queue/", views.technician_queue, name="technician_queue"),
    path("tickets/open/", views.technician_open, name="technician_open"),

    # Shared
    path("tickets/<int:pk>/", views.ticket_detail, name="ticket_detail"),

    # Administrator Dashboard
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-tickets/", views.admin_all_tickets, name="admin_all_tickets"),
    path("categories/", views.admin_categories, name="admin_categories"),

    # Member management (administrator only)
    path("members/", views.manage_members, name="manage_members"),
    path("members/register/", views.register_member, name="register_member"),
    path("members/<int:pk>/edit/", views.edit_member, name="edit_member"),
    path("members/<int:pk>/reset-password/", views.reset_member_password, name="reset_member_password"),

    # Self-service
    path("accounts/profile/", views.edit_profile, name="edit_profile"),
    path("accounts/change-password/", views.change_password, name="change_password"),
]
