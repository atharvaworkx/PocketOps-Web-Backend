from django.contrib import admin

from .models import RequestHistory


@admin.register(RequestHistory)
class RequestHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "method", "url", "status_code", "execution_time_ms", "user", "created_at")
    list_filter = ("method", "status_code", "created_at")
    search_fields = ("url", "user__username")
