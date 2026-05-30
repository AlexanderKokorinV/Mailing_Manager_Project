from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    # Убираем username из отображения в таблице
    list_display = ("email", "country", "is_staff", "is_active")
    # Отключаем фильтрацию по username
    list_filter = ("is_staff", "is_superuser", "is_active")
    # Поиск теперь ведем по email
    search_fields = ("email",)
    ordering = ("email",)

    # Полностью пересобираем структуру полей в админке без username
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Личные данные", {"fields": ("phone_number", "avatar", "country")}),
        (
            "Права доступа",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Важные даты", {"fields": ("last_login", "date_joined")}),
    )
    # Поля для создания нового пользователя в админке
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password"),
            },
        ),
    )
