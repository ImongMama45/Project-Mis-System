# calendar_system/views.py - UPDATED VERSION
import logging

from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import MaintenanceSchedule
from .serializers import MaintenanceScheduleSerializer
from django.contrib.auth.models import User
from django.utils.dateparse import parse_date
from maintenance.models import MaintenanceRequest
from accounts.permissions import is_staff_or_admin

logger = logging.getLogger(__name__)


class SetScheduleView(APIView):
    """Get, create, or update a schedule for a maintenance request"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            schedule = MaintenanceSchedule.objects.select_related(
                "request", "assigned_staff"
            ).get(request_id=pk)
            serializer = MaintenanceScheduleSerializer(schedule)
            return Response(serializer.data)
        except MaintenanceSchedule.DoesNotExist:
            return Response({"error": "Schedule not found"}, status=404)

    def post(self, request, pk):
        if not is_staff_or_admin(request.user):
            return Response({"error": "Only staff or admins can schedule requests"}, status=403)

        # Get the maintenance request
        try:
            maintenance_request = MaintenanceRequest.objects.get(id=pk)
        except MaintenanceRequest.DoesNotExist:
            return Response({"error": "Request not found"}, status=404)

        # Extract data
        schedule_date = request.data.get("schedule_date")
        estimated_duration = request.data.get("estimated_duration", "")
        assigned_staff_id = request.data.get("assigned_staff")

        if not schedule_date:
            return Response({"error": "schedule_date is required"}, status=400)

        # Parse to a real date: the raw string broke the notification signal (str has no strftime)
        try:
            parsed_date = parse_date(str(schedule_date)[:10])
        except ValueError:
            parsed_date = None
        if parsed_date is None:
            return Response({"error": "schedule_date must be in YYYY-MM-DD format"}, status=400)
        schedule_date = parsed_date

        if assigned_staff_id:
            if not User.objects.filter(id=assigned_staff_id).exists():
                return Response({"error": "Invalid assigned_staff"}, status=400)
        else:
            assigned_staff_id = None

        # Check if schedule already exists
        schedule, created = MaintenanceSchedule.objects.update_or_create(
            request=maintenance_request,
            defaults={
                "schedule_date": schedule_date,
                "estimated_duration": estimated_duration,
                "assigned_staff_id": assigned_staff_id,
            }
        )

        serializer = MaintenanceScheduleSerializer(schedule)
        return Response(
            {
                **serializer.data,
                "created": created,
                "message": "Schedule created successfully" if created else "Schedule updated successfully",
            },
            status=201 if created else 200,
        )


class CalendarMonthView(APIView):
    """Get all schedules for a specific month"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        year = request.query_params.get("year")
        month = request.query_params.get("month")

        if not year or not month:
            return Response({"error": "year and month required"}, status=400)
        try:
            year, month = int(year), int(month)
        except (TypeError, ValueError):
            return Response({"error": "year and month must be integers"}, status=400)

        # ✅ CRITICAL FIX: Add select_related and prefetch_related
        # This fetches all nested data in ONE query instead of N+1 queries
        schedules = MaintenanceSchedule.objects.filter(
            schedule_date__year=year, 
            schedule_date__month=month
        ).select_related(
            "request",  # Fetch the maintenance request
            "request__building",  # Fetch the building
            "request__floor",  # Fetch the floor
            "request__room",  # Fetch the room
            "request__assigned_to",  # Fetch assigned user
            "assigned_staff"  # Fetch schedule assigned staff
        ).exclude(
            request__status='for_approval'  # ✅ Exclude for_approval at DB level
        )

        serializer = MaintenanceScheduleSerializer(schedules, many=True)
        logger.debug("CalendarMonthView %s-%s: %d schedules", year, month, len(serializer.data))
        return Response(serializer.data)


# ✅ BONUS: Add this view to get ALL schedules (for debugging/fallback)
class CalendarAllView(APIView):
    """Get all schedules (for debugging or if month filter doesn't work)"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        schedules = MaintenanceSchedule.objects.all().select_related(
            "request",
            "request__building",
            "request__floor",
            "request__room",
            "request__assigned_to",
            "assigned_staff"
        ).exclude(
            request__status='for_approval'
        )

        serializer = MaintenanceScheduleSerializer(schedules, many=True)
        return Response(serializer.data)