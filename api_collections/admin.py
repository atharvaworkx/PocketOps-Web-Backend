from django.contrib import admin

from .models import Collection


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "workspace", "user", "created_at")
    list_filter = ("created_at",)
    search_fields = ("name", "workspace__name", "user__username")
