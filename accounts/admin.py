from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User
from reports.admin import (
    send_message_to_selected_users
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User
    actions = [send_message_to_selected_users]
    list_display = ("employee_code", "full_name", "is_staff", "is_active")
    ordering = ("employee_code",)

    fieldsets = (
        (None, {"fields": ("employee_code", "password")}),
        ("Personal info", {"fields": ("full_name",)}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions","is_team_lead", "role")}),
        ("Important dates", {"fields": ("last_login",)}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("employee_code", "password1", "password2", "is_staff", "is_superuser"),
        }),
    )

    search_fields = ("employee_code",)

    
