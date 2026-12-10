from django.contrib import admin

from .models import Monitor, MonitorCheckRun, MonitorResult, Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display  = ["title", "level", "is_read", "user", "created_at"]
    list_filter   = ["level", "is_read"]
    ordering      = ["-created_at"]


class MonitorResultInline(admin.TabularInline):
    model = MonitorResult
    extra = 0
    readonly_fields = ["request_name", "method", "url", "status_code",
                       "is_up", "failure_reason", "failure_detail", "execution_time_ms", "checked_at"]
    can_delete = False


class MonitorCheckRunInline(admin.TabularInline):
    model = MonitorCheckRun
    extra = 0
    readonly_fields = ["started_at", "finished_at", "total_requests", "passed", "failed"]
    can_delete = False
    show_change_link = True


@admin.register(Monitor)
class MonitorAdmin(admin.ModelAdmin):
    list_display = ["name", "collection", "is_active", "check_interval_minutes", "last_checked_at"]
    list_filter = ["is_active"]
    inlines = [MonitorCheckRunInline]


@admin.register(MonitorCheckRun)
class MonitorCheckRunAdmin(admin.ModelAdmin):
    list_display = ["monitor", "started_at", "total_requests", "passed", "failed"]
    inlines = [MonitorResultInline]


@admin.register(MonitorResult)
class MonitorResultAdmin(admin.ModelAdmin):
    list_display = ["request_name", "method", "url", "status_code", "is_up",
                    "failure_reason", "execution_time_ms", "checked_at"]
    list_filter = ["is_up", "failure_reason"]
