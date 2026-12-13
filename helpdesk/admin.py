from django.contrib import admin

from .models import AuditLog, Category, Comment, Department, Profile, Ticket


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "role", "department", "must_change_password"]
    list_filter = ["role", "department", "must_change_password"]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "description"]


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ["author", "text", "created_at"]


class AuditLogInline(admin.TabularInline):
    model = AuditLog
    extra = 0
    readonly_fields = ["actor", "action", "timestamp"]


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ["ref", "subject", "category", "priority", "status", "created_by", "assigned_to", "created_at"]
    list_filter = ["status", "priority", "category", "department"]
    search_fields = ["ref", "subject", "description"]
    readonly_fields = ["ref", "created_at", "updated_at"]
    inlines = [CommentInline, AuditLogInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["ticket", "author", "created_at"]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["ticket", "actor", "action", "timestamp"]
    list_filter = ["action"]
