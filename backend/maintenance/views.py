# maintenance/views.py
from rest_framework import generics, permissions, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.models import User
from accounts.permissions import IsStaffOrAdminRole, is_staff_or_admin

from .models import MaintenanceRequest
from .serializers import (
    MaintenanceRequestSerializer,
    ClaimRequestSerializer,
    CompleteRequestSerializer,
)


# Anyone can submit
class CreateRequestView(generics.CreateAPIView):
    queryset = MaintenanceRequest.objects.all()
    serializer_class = MaintenanceRequestSerializer
    
    def perform_create(self, serializer):
        user = self.request.user if self.request.user and self.request.user.is_authenticated else None
        extra = {"created_by": user}
        if user and not is_staff_or_admin(user):
            profile_role = (getattr(getattr(user, "staffprofile", None), "role", "") or "").lower()
            if "instructor" not in profile_role and "faculty" not in profile_role:
                extra["role"] = "student"
        serializer.save(**extra)


# Staff + admin can see all; regular users only see their own (unless filtering a blueprint room)
class ListRequestsView(generics.ListAPIView):
    serializer_class = MaintenanceRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None  # frontend expects the full list (counts/analytics were capped at PAGE_SIZE)

    def get_queryset(self):
        from django.db.models import Q
        queryset = MaintenanceRequest.objects.all().order_by("-created_at")
        user = self.request.user
        room_id = self.request.query_params.get('room', None)
        building_id = self.request.query_params.get('building', None)
        floor_id = self.request.query_params.get('floor', None)

        if not is_staff_or_admin(user) and not (room_id or building_id or floor_id):
            full_name = f"{user.first_name} {user.last_name}".strip()
            own_q = Q(created_by=user) | Q(requester_name__iexact=user.username)
            if full_name:
                own_q |= Q(requester_name__iexact=full_name)
            queryset = queryset.filter(own_q)
        
        # ✅ Filter by room if provided
        room_id = self.request.query_params.get('room', None)
        if room_id:
            queryset = queryset.filter(room_id=room_id)
        
        # ✅ Filter by building if provided
        building_id = self.request.query_params.get('building', None)
        if building_id:
            queryset = queryset.filter(building_id=building_id)
        
        # ✅ Filter by floor if provided
        floor_id = self.request.query_params.get('floor', None)
        if floor_id:
            queryset = queryset.filter(floor_id=floor_id)
        
        return queryset


class ListUserRequestsView(generics.ListAPIView):
    serializer_class = MaintenanceRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if is_staff_or_admin(user):
            return MaintenanceRequest.objects.all().order_by("-created_at")
        # Regular users see only their own requests
        return MaintenanceRequest.objects.filter(created_by=user).order_by("-created_at")


# ✅ NEW: Approve/Reject and Detail endpoint
class ApproveRejectRequestView(APIView):
    """Get request detail or Admin/Staff can approve, reject, or update maintenance requests"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            maintenance = MaintenanceRequest.objects.select_related(
                'building', 'floor', 'room', 'assigned_to', 'created_by'
            ).get(id=pk)
        except MaintenanceRequest.DoesNotExist:
            return Response({"error": "Request not found"}, status=404)
        serializer = MaintenanceRequestSerializer(maintenance)
        return Response(serializer.data)

    def patch(self, request, pk):
        if not is_staff_or_admin(request.user):
            return Response({"error": "Only staff or admins can update requests"}, status=403)
        try:
            maintenance = MaintenanceRequest.objects.get(id=pk)
        except MaintenanceRequest.DoesNotExist:
            return Response({"error": "Request not found"}, status=404)

        new_status = request.data.get('status')
        rejection_reason = request.data.get('rejection_reason', '')

        # Validate status
        valid_statuses = ['pending', 'approved', 'rejected', 'in_progress', 'completed']
        if new_status not in valid_statuses:
            return Response(
                {"error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"},
                status=400
            )

        # Update status
        maintenance.status = new_status
        
        # Save rejection reason if rejecting
        if new_status == 'rejected':
            if rejection_reason and rejection_reason.strip():
                maintenance.rejection_reason = rejection_reason
            else:
                # If no reason provided but status is rejected, require it
                return Response(
                    {"error": "Rejection reason is required when rejecting a request"},
                    status=400
                )
        
        # Handle assigned_to if provided (admin assignment)
        assigned_to = request.data.get('assigned_to')
        if assigned_to is not None:  # Check for None to allow empty string
            if assigned_to == '':  # Unassign
                maintenance.assigned_to = None
            else:
                try:
                    user_id = int(assigned_to)
                    user = User.objects.get(id=user_id)
                    maintenance.assigned_to = user
                except (ValueError, User.DoesNotExist):
                    return Response({"error": "Invalid user ID"}, status=400)
        
        maintenance.save()
        
        serializer = MaintenanceRequestSerializer(maintenance)
        return Response(serializer.data)


class AnalyticsView(APIView):
    permission_classes = [permissions.IsAdminUser]
    
    def get(self, request):
        # Pre-calculated analytics
        # This would be more efficient than processing on frontend
        return Response({
            'avg_response_time': 0,
            'avg_completion_time': 0,
            # etc.
        })


# Staff claims a request
class ClaimRequestView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsStaffOrAdminRole]

    def post(self, request, pk):
        try:
            maintenance = MaintenanceRequest.objects.get(id=pk)
        except MaintenanceRequest.DoesNotExist:
            return Response({"error": "Request not found"}, status=404)
            
        if maintenance.assigned_to is not None:
            return Response({"error": "Already taken"}, status=400)

        # Assign to the user directly (not staff profile)
        maintenance.assigned_to = request.user
        maintenance.status = "in_progress"
        maintenance.save()
        return Response({"message": "Request claimed successfully"})


# Staff completes the task
class CompleteRequestView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsStaffOrAdminRole]

    def post(self, request, pk):
        try:
            maintenance = MaintenanceRequest.objects.get(id=pk)
        except MaintenanceRequest.DoesNotExist:
            return Response({"error": "Request not found"}, status=404)
        
        # ✅ Handle assigned_to if provided (admin only)
        assigned_to = request.data.get('assigned_to')
        if assigned_to:
            try:
                user_id = int(assigned_to)
                user = User.objects.get(id=user_id)
                maintenance.assigned_to = user
            except (ValueError, User.DoesNotExist):
                return Response({"error": "Invalid user ID"}, status=400)
            
        serializer = CompleteRequestSerializer(
            maintenance, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save(status="completed")
            return Response({"message": "Request completed"})
        return Response(serializer.errors, status=400)


# ✅ FIXED: Update status endpoint
class UpdateStatusView(APIView):
    """Update maintenance request status and details"""
    permission_classes = [permissions.IsAuthenticated, IsStaffOrAdminRole]
    
    def post(self, request, pk):
        try:
            maintenance_request = MaintenanceRequest.objects.get(id=pk)
        except MaintenanceRequest.DoesNotExist:
            return Response({"error": "Request not found"}, status=404)

        data = request.data.copy() if hasattr(request.data, 'copy') else dict(request.data)
        if 'notes' in data and 'completion_notes' not in data:
            data['completion_notes'] = data['notes']
        if 'image' in data and 'completion_photo' not in data:
            data['completion_photo'] = data['image']
        if 'rejection_reason' in data:
            maintenance_request.rejection_reason = data['rejection_reason']
        
        # Use the serializer to validate and save
        serializer = CompleteRequestSerializer(
            maintenance_request, 
            data=data, 
            partial=True
        )
        
        if serializer.is_valid():
            serializer.save()
            # Return the full request data
            response_serializer = MaintenanceRequestSerializer(maintenance_request)
            return Response(response_serializer.data)
        
        return Response(serializer.errors, status=400)


class MaintenanceDetailView(APIView):
    """Get detailed information about a single maintenance request"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, pk):
        try:
            maintenance = MaintenanceRequest.objects.select_related(
                'building', 'floor', 'room', 'assigned_to', 'created_by'
            ).get(id=pk)
        except MaintenanceRequest.DoesNotExist:
            return Response({"error": "Request not found"}, status=404)
        
        serializer = MaintenanceRequestSerializer(maintenance)
        
        # Also include schedule if exists
        schedule = None
        if hasattr(maintenance, 'schedule'):
            from calendar_system.serializers import MaintenanceScheduleSerializer
            schedule = MaintenanceScheduleSerializer(maintenance.schedule).data
        
        return Response({
            "request": serializer.data,
            "schedule": schedule
        })