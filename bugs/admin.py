from django.contrib import admin

from .models import BugReport


@admin.register(BugReport)
class BugReportAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_id",
        "title",
        "user",
        "category",
        "priority",
        "status",
        "created_at",
    )
    list_filter = ("status", "priority", "category", "created_at")
    list_editable = ("status", "priority")
    search_fields = ("ticket_id", "title", "description", "user__username", "user__email")
    readonly_fields = ("ticket_id", "user", "created_at", "updated_at")
