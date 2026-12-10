from django.contrib import admin

from .models import Environment, EnvironmentVariable


class EnvironmentVariableInline(admin.TabularInline):
    model = EnvironmentVariable
    extra = 1


@admin.register(Environment)
class EnvironmentAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "workspace", "user", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "workspace__name", "user__username")
    inlines = [EnvironmentVariableInline]
