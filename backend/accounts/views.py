from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from rest_framework.views import APIView
from .serializers import RegisterSerializer, UserSerializer,StaffProfileSerializer

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from .models import StaffProfile
from .permissions import IsAdminRole, is_admin

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    
    def perform_create(self, serializer):
        # Save the user with the role
        serializer.save()

class CurrentUserStaffProfileView(APIView):
    """
    Get current user's staff profile
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            staff_profile = StaffProfile.objects.select_related('user').get(user=request.user)
            serializer = StaffProfileSerializer(staff_profile)
            return Response(serializer.data)
        except StaffProfile.DoesNotExist:
            return Response(
                {'error': 'Staff profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )

class StaffProfileViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing staff profiles
    """
    queryset = StaffProfile.objects.all().select_related('user')
    serializer_class = StaffProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        # Listing, creating and deleting accounts is admin-only.
        # Retrieve/update are also allowed for the profile's owner (checked in get_object).
        if self.action in ('list', 'create', 'destroy'):
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get_object(self):
        obj = super().get_object()
        if not is_admin(self.request.user) and obj.user_id != self.request.user.id:
            raise PermissionDenied("You can only access your own profile.")
        return obj

    def list(self, request):
        """Get all staff profiles"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def create(self, request):
        """Create a new staff member"""
        try:
            role = request.data.get('role', 'staff')
            normalized_role = (role or 'staff').lower().strip()
            is_staff = normalized_role in ['admin', 'administrator', 'staff', 'maintenance staff'] or 'staff' in normalized_role
            is_superuser = normalized_role in ['admin', 'administrator']

            # Create user
            user_data = {
                'username': request.data.get('username'),
                'email': request.data.get('email', ''),
                'first_name': request.data.get('first_name', ''),
                'last_name': request.data.get('last_name', ''),
                'is_active': request.data.get('is_active', True)
            }
            
            user = User.objects.create_user(
                username=user_data['username'],
                email=user_data['email'],
                password=request.data.get('password'),
                first_name=user_data['first_name'],
                last_name=user_data['last_name'],
                is_active=user_data['is_active'],
                is_staff=is_staff,
                is_superuser=is_superuser,
            )
            
            # Get or create staff profile (signal already creates it)
            staff_profile, _ = StaffProfile.objects.get_or_create(user=user)
            staff_profile.role = role
            staff_profile.contact_number = request.data.get('contact_number', '')
            staff_profile.specialization = request.data.get('specialization', '')
            staff_profile.save()
            
            serializer = self.get_serializer(staff_profile)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def update(self, request, pk=None):
        """Update a staff member"""
        staff_profile = self.get_object()  # raises 404/403 outside the catch-all below
        try:
            user = staff_profile.user
            requester_is_admin = is_admin(request.user)

            # Update user fields
            user.email = request.data.get('email', user.email)
            user.first_name = request.data.get('first_name', user.first_name)
            user.last_name = request.data.get('last_name', user.last_name)

            # Privileged fields: only admins may change them
            # (users change their own password via /change-password/).
            if requester_is_admin:
                user.username = request.data.get('username', user.username)
                user.is_active = request.data.get('is_active', user.is_active)

                password = request.data.get('password')
                if password:
                    user.set_password(password)

                new_role = request.data.get('role')
                if new_role:
                    normalized_role = new_role.lower().strip()
                    staff_profile.role = new_role
                    user.is_superuser = normalized_role in ['admin', 'administrator']
                    user.is_staff = user.is_superuser or 'staff' in normalized_role

            user.save()

            # Update staff profile fields
            staff_profile.contact_number = request.data.get('contact_number', staff_profile.contact_number)
            staff_profile.specialization = request.data.get('specialization', staff_profile.specialization)
            staff_profile.save()
            
            serializer = self.get_serializer(staff_profile)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def destroy(self, request, pk=None):
        """Delete a staff member"""
        try:
            staff_profile = self.get_object()
            user = staff_profile.user
            user.delete()  # This will cascade delete the staff profile
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )


# accounts/views.py

import logging
logger = logging.getLogger(__name__)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_profile(request):
    user = request.user
    logger.info(f"Profile requested for user: {user.username}")
    
    try:
        staff_profile = user.staffprofile
        logger.info(f"Staff profile found - Role: {staff_profile.role}")
        
        response_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'role': staff_profile.role,
            'staffprofile': f"/api/accounts/staff-management/{staff_profile.id}/",
            'staff_profile': {
                'id': staff_profile.id,
                'role': staff_profile.role,
                'contact_number': staff_profile.contact_number,
                'specialization': staff_profile.specialization,
            }
        }
        logger.info(f"Returning profile data: {response_data}")
        return Response(response_data)
        
    except Exception as e:
        logger.error(f"Error fetching profile: {str(e)}")
        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'role': 'user',
            'error': str(e)
        })

# accounts/views.py

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def debug_user(request):
    """Debug endpoint to see user and profile data"""
    user = request.user
    try:
        staff_profile = user.staffprofile
        return Response({
            'user_id': user.id,
            'username': user.username,
            'has_staff_profile': True,
            'staff_profile_role': staff_profile.role,
            'staff_profile_id': staff_profile.id,
        })
    except:
        return Response({
            'user_id': user.id,
            'username': user.username,
            'has_staff_profile': False,
            'error': 'No staff profile found'
        })

@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminRole])  # was AllowAny: leaked every username/role publicly
def debug_all_users(request):
    """Debug endpoint to see all users and roles"""
    users_data = []
    for user in User.objects.all():
        try:
            profile = user.staffprofile
            users_data.append({
                'username': user.username,
                'has_profile': True,
                'role': profile.role,
            })
        except:
            users_data.append({
                'username': user.username,
                'has_profile': False,
                'role': None,
            })
    return Response(users_data)

 # accounts/views.py

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_staff(request):
    """
    Get all staff members (admin only)
    Used for the assignment dropdown
    """
    # Role check is case-insensitive and also accepts "administrator" / superusers
    if not is_admin(request.user):
        return Response(
            {'error': 'Only admins can view all staff members'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get all staff and admin profiles (exclude regular users)
    staff_profiles = StaffProfile.objects.exclude(
        role__iexact='user'
    ).select_related('user').order_by('user__first_name', 'user__last_name')
    
    serializer = StaffProfileSerializer(staff_profiles, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """Change current user's password"""
    user = request.user
    old_password = request.data.get('old_password') or request.data.get('current_password')
    new_password = request.data.get('new_password')
    new_password_confirm = request.data.get('new_password_confirm') or request.data.get('confirm_password')

    if not old_password or not new_password:
        return Response(
            {'error': 'Current password and new password are required.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if new_password_confirm is not None and new_password != new_password_confirm:
        return Response(
            {'error': 'New passwords do not match.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not user.check_password(old_password):
        return Response(
            {'error': 'Current password is incorrect.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if len(new_password) < 8:
        return Response(
            {'error': 'New password must be at least 8 characters long.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    user.set_password(new_password)
    user.save()
    return Response({'message': 'Password changed successfully.'})
