from rest_framework import serializers
from django.contrib.auth.models import User
from .models import StaffProfile
from .permissions import is_admin


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "is_active"]


class StaffProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = StaffProfile
        fields = [
            "id",
            "user",
            "role",
            "contact_number",
            "specialization",
        ]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    role = serializers.CharField(required=False, default="user")

    class Meta:
        model = User
        fields = ["username", "password", "first_name", "last_name", "email", "role"]

    def create(self, validated_data):
        role = validated_data.pop("role", "user")

        # Only admins may create staff/admin accounts; public sign-ups are always "user".
        request = self.context.get("request")
        if not (request and is_admin(request.user)):
            role = "user"

        normalized_role = (role or "user").lower().strip()

        is_staff = normalized_role in ["admin", "administrator", "staff", "maintenance staff"] or "staff" in normalized_role
        is_superuser = normalized_role in ["admin", "administrator"]

        user = User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            email=validated_data.get("email", ""),
            is_staff=is_staff,
            is_superuser=is_superuser,
        )

        staff_profile, _ = StaffProfile.objects.get_or_create(user=user)
        staff_profile.role = role
        staff_profile.save()

        return user
