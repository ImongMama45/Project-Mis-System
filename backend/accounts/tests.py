from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import StaffProfile
from buildings.models import Building, Floor, Room
from maintenance.models import MaintenanceRequest
from calendar_system.models import MaintenanceSchedule
from notifications.models import Notification


class EndToEndSystemTest(TestCase):
    def setUp(self):
        self.client = APIClient()

        # 1. Create admin via registration / serializer
        self.admin_user = User.objects.create_user(
            username="admin_test",
            password="Password123!",
            email="admin@test.com",
            first_name="Admin",
            last_name="User",
            is_staff=True,
            is_superuser=True,
        )
        self.admin_profile = self.admin_user.staffprofile
        self.admin_profile.role = "admin"
        self.admin_profile.save()

        # 2. Setup building, floor, room
        self.building = Building.objects.create(
            name="Test Building",
            has_floors=True,
            total_floors=2,
        )
        self.floor = Floor.objects.create(
            building=self.building,
            number=1,
            label="Ground Floor",
        )
        self.room = Room.objects.create(
            building=self.building,
            floor=self.floor,
            name="Room 101",
            room_type="classroom",
        )

    def authenticate(self, username, password):
        res = self.client.post(
            "/api/accounts/login/",
            {"username": username, "password": password},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        token = res.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return res.data

    def test_full_system_workflow(self):
        # A. Register a regular user
        reg_res = self.client.post(
            "/api/accounts/register/",
            {
                "username": "student1",
                "password": "Password123!",
                "first_name": "Juan",
                "last_name": "Dela Cruz",
                "email": "juan@test.com",
                "role": "user",
            },
            format="json",
        )
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)

        # B. Login as user and check profile
        self.authenticate("student1", "Password123!")
        profile_res = self.client.get("/api/accounts/profile/")
        self.assertEqual(profile_res.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_res.data["role"], "user")
        self.assertIn("id", profile_res.data["staff_profile"])

        # C. User creates a maintenance request
        req_res = self.client.post(
            "/api/maintenance/requests/create/",
            {
                "requester_name": "Juan Dela Cruz",
                "role": "student",
                "description": "Broken air conditioner",
                "building_id": self.building.id,
                "floor_id": self.floor.id,
                "room_id": self.room.id,
            },
            format="json",
        )
        self.assertEqual(req_res.status_code, status.HTTP_201_CREATED)
        req_id = req_res.data["id"]
        self.assertEqual(req_res.data["created_by"], profile_res.data["id"])

        # Check that admin received a notification for new request
        self.assertTrue(
            Notification.objects.filter(
                user=self.admin_user, maintenance_request_id=req_id
            ).exists()
        )

        # D. Admin logs in, creates a staff member via staff-management endpoint
        self.authenticate("admin_test", "Password123!")
        staff_create_res = self.client.post(
            "/api/accounts/staff-management/",
            {
                "username": "staff1",
                "password": "Password123!",
                "first_name": "Pedro",
                "last_name": "Penduko",
                "email": "pedro@test.com",
                "role": "staff",
                "contact_number": "09123456789",
                "specialization": "HVAC",
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(staff_create_res.status_code, status.HTTP_201_CREATED)
        staff_user_id = staff_create_res.data["user"]["id"]

        # E. Admin approves the maintenance request
        approve_res = self.client.patch(
            f"/api/maintenance/requests/{req_id}/",
            {"status": "approved"},
            format="json",
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        self.assertEqual(approve_res.data["status"], "approved")

        # F. Admin schedules the request
        sched_res = self.client.post(
            f"/api/calendar/schedule/{req_id}/",
            {
                "schedule_date": "2026-12-01",
                "estimated_duration": "2 hours",
                "assigned_staff": staff_user_id,
            },
            format="json",
        )
        self.assertEqual(sched_res.status_code, status.HTTP_201_CREATED)

        # Verify GET schedule and GET calendar
        get_sched = self.client.get(f"/api/calendar/schedule/{req_id}/")
        self.assertEqual(get_sched.status_code, status.HTTP_200_OK)
        get_cal = self.client.get("/api/calendar/calendar/")
        self.assertEqual(get_cal.status_code, status.HTTP_200_OK)
        self.assertEqual(len(get_cal.data), 1)

        # G. Staff logs in, claims the request, updates status, and completes it
        self.authenticate("staff1", "Password123!")
        claim_res = self.client.post(f"/api/maintenance/requests/{req_id}/claim/")
        self.assertEqual(claim_res.status_code, status.HTTP_200_OK)

        update_res = self.client.post(
            f"/api/maintenance/requests/{req_id}/update-status/",
            {"status": "in_progress", "notes": "Replaced capacitor"},
            format="json",
        )
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(update_res.data["completion_notes"], "Replaced capacitor")

        complete_res = self.client.post(
            f"/api/maintenance/requests/{req_id}/complete/",
            {"completion_notes": "AC fixed and tested"},
            format="json",
        )
        self.assertEqual(complete_res.status_code, status.HTTP_200_OK)

        # H. Staff changes password
        pw_res = self.client.post(
            "/api/accounts/change-password/",
            {
                "old_password": "Password123!",
                "new_password": "NewPassword123!",
                "new_password_confirm": "NewPassword123!",
            },
            format="json",
        )
        self.assertEqual(pw_res.status_code, status.HTTP_200_OK)

        # I. User checks notifications
        self.authenticate("student1", "Password123!")
        notif_res = self.client.get("/api/notifications/my/")
        self.assertEqual(notif_res.status_code, status.HTTP_200_OK)
        results = notif_res.data.get("results", notif_res.data)
        self.assertGreaterEqual(len(results), 2)



class PermissionRegressionTest(TestCase):
    """Guards against privilege escalation and the schedule-date crash."""

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username="boss", password="Password123!", is_staff=True, is_superuser=True
        )
        self.admin.staffprofile.role = "admin"
        self.admin.staffprofile.save()
        self.user = User.objects.create_user(username="plain", password="Password123!")
        self.other = User.objects.create_user(username="other", password="Password123!")
        self.building = Building.objects.create(name="B", has_floors=False, total_floors=1)
        self.req = MaintenanceRequest.objects.create(
            description="Leak", building=self.building, created_by=self.user
        )

    def as_user(self, user):
        self.client.force_authenticate(user=user)

    def test_public_register_cannot_choose_admin_role(self):
        res = self.client.post(
            "/api/accounts/register/",
            {"username": "sneaky", "password": "Password123!", "role": "admin"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        sneaky = User.objects.get(username="sneaky")
        self.assertFalse(sneaky.is_superuser)
        self.assertFalse(sneaky.is_staff)
        self.assertEqual(sneaky.staffprofile.role, "user")

    def test_admin_register_can_choose_role(self):
        self.as_user(self.admin)
        res = self.client.post(
            "/api/accounts/register/",
            {"username": "newstaff", "password": "Password123!", "role": "staff"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.get(username="newstaff").is_staff)

    def test_regular_user_cannot_manage_staff(self):
        self.as_user(self.user)
        res = self.client.post(
            "/api/accounts/staff-management/",
            {"username": "x", "password": "Password123!", "role": "admin"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        res = self.client.delete(f"/api/accounts/staff-management/{self.other.staffprofile.id}/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        res = self.client.put(
            f"/api/accounts/staff-management/{self.other.staffprofile.id}/",
            {"first_name": "Hacked"}, format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_can_edit_own_profile_but_not_role(self):
        self.as_user(self.user)
        res = self.client.put(
            f"/api/accounts/staff-management/{self.user.staffprofile.id}/",
            {"first_name": "Plain", "role": "admin", "contact_number": "123"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Plain")
        self.assertEqual(self.user.staffprofile.role, "user")
        self.assertFalse(self.user.is_superuser)

    def test_regular_user_cannot_change_request_status(self):
        self.as_user(self.user)
        res = self.client.patch(f"/api/maintenance/requests/{self.req.id}/", {"status": "completed"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        res = self.client.post(f"/api/maintenance/requests/{self.req.id}/claim/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_debug_all_users_not_public(self):
        res = self.client.get("/api/accounts/debug-all/")
        self.assertIn(res.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_schedule_with_string_date_and_bad_date(self):
        self.as_user(self.admin)
        res = self.client.post(f"/api/calendar/schedule/{self.req.id}/", {"schedule_date": "2026-12-20"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Notification.objects.filter(user=self.user, message__contains="December 20, 2026").exists())
        res = self.client.post(f"/api/calendar/schedule/{self.req.id}/", {"schedule_date": "not-a-date"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_request_list_not_truncated(self):
        MaintenanceRequest.objects.bulk_create(
            [MaintenanceRequest(description=f"r{i}", building=self.building) for i in range(120)]
        )
        self.as_user(self.admin)
        res = self.client.get("/api/maintenance/requests/")
        self.assertIsInstance(res.data, list)
        self.assertEqual(len(res.data), 121)

    def test_student_submission_sets_student_role_and_isolates_list(self):
        other = User.objects.create_user(username="other_u", password="Password123!")
        MaintenanceRequest.objects.create(
            requester_name="Other Student",
            description="someone else's trash report",
            building=self.building,
            created_by=other,
            role="student",
        )
        self.as_user(self.user)
        created = self.client.post(
            "/api/maintenance/requests/create/",
            {
                "requester_name": "Regular User",
                "description": "uncollected trash near hallway",
                "building_id": self.building.id,
                "role": "staff",
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["role"], "student")

        listed = self.client.get("/api/maintenance/requests/")
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        ids = {item["id"] for item in listed.data}
        self.assertIn(created.data["id"], ids)
        self.assertNotIn(
            MaintenanceRequest.objects.get(created_by=other).id,
            ids,
        )
