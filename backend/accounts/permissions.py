from rest_framework.permissions import BasePermission

ADMIN_ROLES = {"admin", "administrator"}


def get_role(user):
    """Return the user's normalized StaffProfile role ('' if none)."""
    profile = getattr(user, "staffprofile", None)
    return (getattr(profile, "role", "") or "").lower().strip()


def is_admin(user):
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or get_role(user) in ADMIN_ROLES


def is_staff_or_admin(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_staff or is_admin(user):
        return True
    return "staff" in get_role(user)


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return is_admin(request.user)


class IsStaffOrAdminRole(BasePermission):
    def has_permission(self, request, view):
        return is_staff_or_admin(request.user)
