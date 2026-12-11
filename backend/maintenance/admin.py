from django.contrib import admin
from .models import MaintenanceRequest


@admin.register(MaintenanceRequest)
class MaintenanceRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "requester_name",
        "building",
        "floor",
        "room",
        "description",
        "issue_photo",
        "status",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "building", "role", "created_at")
    search_fields = ("requester_name", "description", "room__name", "building__name")
