from django.db import models
from accounts.models import User
from buildings.models import Building, Floor, Room


class MaintenanceRequest(models.Model):
    ROLE_CHOICES = [
        ("student", "Student"),
        ("instructor", "Instructor"),
        ("staff", "Staff"),
        ("user", "User"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
    ]

    # Request info
    requester_name = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Name of the person requesting maintenance"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="staff")
    section = models.CharField(max_length=50, blank=True, null=True)
    student_id = models.CharField(max_length=50, blank=True, null=True)

    description = models.TextField()
    issue_photo = models.ImageField(upload_to="issue_photos/", null=True, blank=True)

    # Location
    building = models.ForeignKey(Building, on_delete=models.SET_NULL, null=True)
    floor = models.ForeignKey(Floor, on_delete=models.SET_NULL, null=True, blank=True)
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True)

    # Status & timestamps
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    rejection_reason = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Staff assigned
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_assigned_requests",
        help_text="Staff member assigned to this request"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_maintenance_requests",
        help_text="User who created this request"
    )

    # Completion details
    completion_notes = models.TextField(null=True, blank=True)
    completion_photo = models.ImageField(
        upload_to="completed_photos/", null=True, blank=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Request #{self.id} - {self.description[:50]} ({self.status})"

    def get_status_display(self):
        """Return human-readable status"""
        status_map = {
            'pending': 'Pending',
            'for_approval': 'For Approval',
            'approved': 'Approved',
            'in_progress': 'In Progress',
            'completed': 'Completed',
            'rejected': 'Rejected',
        }
        return status_map.get(self.status, self.status.title())