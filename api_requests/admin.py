from django.contrib import admin

from .models import ApiRequest


@admin.register(ApiRequest)
class ApiRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "method", "url", "collection", "user", "updated_at")
    list_filter = ("method", "auth_type", "body_type", "updated_at")
    search_fields = ("name", "url", "collection__name", "user__username")
