from django.shortcuts import render
from rest_framework import status
from rest_framework import generics,permissions
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Profile, AuditLog, IdentitySnapshot
from .serializers import ProfileSerializer, RegisterSerializer,ChangePasswordSerializer, AuditLogSerializer, IdentitySnapshotSerializer
from .permissions import IsContextAllowed
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from datetime import datetime
from rest_framework import filters
from django.db import transaction
from django.core.cache import cache
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from drf_spectacular.types import OpenApiTypes
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import connection
from django.core.cache import cache
from .tasks import generate_gdpr_export

# Create your views here.
CONTEXT_HEADER_PARAM = OpenApiParameter(
    name='X-Context-Identity',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.HEADER,
    description="Context scope for identity (e.g., legal, social, professional, religious). Defaults to public.",
    required=False,
)

class RegisterView(generics.CreateAPIView):
    '''
    Handles new user registrations
    AllowAny for unauthenticated access so new users can create an account 
    '''
    queryset = User.objects.all()
    permission_classes = [AllowAny] # allow strangers to use this 
    serializer_class = RegisterSerializer

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                user = serializer.save()
        except Exception as e:
            raise e

@extend_schema_view(
    get=extend_schema(parameters=[CONTEXT_HEADER_PARAM]),
    put=extend_schema(parameters=[CONTEXT_HEADER_PARAM]),
    patch=extend_schema(parameters=[CONTEXT_HEADER_PARAM]),
)
class ProfileView(generics.RetrieveUpdateAPIView):
    '''
    This endpoints handle GET and PUT requests for own user profile
    it automatically uses your 'ContextAware' serializer
    '''
    serializer_class = ProfileSerializer
    # Only authenticated users can access this endpoint
    permission_classes = [
        permissions.IsAuthenticated,
        ]
    
    def get_object(self):
        '''
        ensure a user can only get their own profile
        '''
        return Profile.objects.get(user=self.request.user)
    
    def finalize_response(self, request, response, *args, **kwargs):
        '''
        Injects 'Vary' header to support context-aware identity caching
        '''
        response = super().finalize_response(request, response, *args, **kwargs)
        response['Vary'] = 'X-Context-Identity, Accept-Language'
        return response
    
    def retrieve(self, request, *args, **kwargs):
        '''
        context-aware caching
        '''
        user = request.user
        context_scope = getattr(request, 'context_scope', 'public')
        context_lang = getattr(request, 'context_lang', 'en')

        cache_key = f"profile_data_{user.profile.id}_context_{context_scope}_lang_{context_lang}"
        
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)
        
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = serializer.data
        
        cache.set(cache_key, data, timeout=60 * 15)
        
        return Response(data)
    
    def perform_update(self, serializer):
        super().perform_update(serializer)
        user = self.request.user
        contexts = ['public', 'social', 'professional', 'religious', 'legal']

        for ctx in contexts:
            cache_key = f"profile_data_{user.profile.id}_context_{ctx}"
            cache.delete(cache_key)

@extend_schema_view(
    get=extend_schema(parameters=[CONTEXT_HEADER_PARAM]),
) 
class ProfileDetailView(generics.RetrieveUpdateAPIView):
    '''
    View any profile by id (e.g., /api/profiles/<uuid>/)
    Includes an internal audit trigger to log cross-user profile access.
    '''
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        IsContextAllowed
        ]
    lookup_field = 'id'   


    def retrieve(self, request, *args, **kwargs):
        '''
        retrieves a user profile, enforces audit logging and uses Redis for the heavy lifting
        '''
        # standard logic first
        instance = self.get_object()
        # ALWAYS log the access, even if we are about to serve a cached response
        if hasattr(self,'_log_access'):
            self._log_access(request, instance)

        # construct the unique cache key
        context_scope = getattr(request, 'context_scope', 'public')
        context_lang = getattr(request, 'context_lang', 'en')
        cache_key = f"profile_data_{instance.id}_context_{context_scope}_lang_{context_lang}"

        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)
        
        serializer = self.get_serializer(instance)
        data = serializer.data

        cache.set(cache_key, data, timeout=60 * 15)

        return Response(data)
    
    def _log_access(self, request, target_profile):
        """
        handle audit logging
        """
        # records only visitor is not owner
        if request.user != target_profile.user:
            context = getattr(request,'context_scope','public')

            AuditLog.objects.create(
                actor=request.user,
                target_profile=target_profile,
                context_accessed=context,
                status='SUCCESS'
            )

class ProfileSearchView(generics.ListAPIView):
    '''
    Allow users to search for other users by their username.
    URL: /api/profiles/search/?search=junhao
    '''
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Profile.objects.all()
    
    filter_backends = [filters.SearchFilter]
    # Allow to search for username and email
    search_fields = ['user__username'] 

    def get_queryset(self):
        # exclude current user
        return Profile.objects.exclude(user=self.request.user).order_by('user__username')

@extend_schema(
    summary="GDPR Data Export",
    description="Async Aggregates and exports all user data in compliance with GDPR Article 20.",
    responses={202: inline_serializer(
        name="ExportResponse",
        fields={
            "status": serializers.CharField(),
            "message": serializers.CharField()
        }
    )}
)
class ExportView(APIView):
    """
    Async Aggregates all data 
    """
    permission_classes = [permissions.IsAuthenticated]


    def get(self,request):
        # dispatch the job to the Celery worker via Redis
        generate_gdpr_export.delay(request.user.id)
        
        return Response({
            "status": "processing",
            "message": "Your GDPR data export request has been queued. You will receive an email with a secure download link shortly."
        }, status=status.HTTP_202_ACCEPTED)

@extend_schema(
    summary="GDPR Right to Erasure (Account Deletion)",
    description="Permanently deletes the user account. Requires password confirmation.",
    request=inline_serializer(
        name="DeleteAccountRequest",
        fields={
            "password": serializers.CharField(write_only=True, required=True, help_text="User's current password for confirmation.")
        }
    ),
    responses={204: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT}
)
class DeleteView(APIView):
    """
    GDPR Right to Erasure
    Requires Password Confirmation to prevent accidents/hacks.
    """
    permission_classes = [permissions.IsAuthenticated]



    def delete(self, request):
        user = request.user
        
        # Password Confirmation
        # We expect a JSON body: { "password": "my_secret_password" }
        password = request.data.get("password")
        
        if not password:
            return Response(
                {"error": "Security Requirement: Password confirmation is required to delete this account."}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verify the password matches the logged-in user
        if not user.check_password(password):
            return Response(
                {"error": "Security Alert: Invalid password. Account deletion stopped."}, 
                status=status.HTTP_403_FORBIDDEN
            )

        # LOGGING
        print(f"GDPR PURGE: User {user.username} has requested permanent deletion.")

        # EXECUTE DELETION
        user.delete()
        
        return Response(
            {"message": "Account permanently deleted in compliance with GDPR Right to Erasure."}, 
            status=status.HTTP_204_NO_CONTENT
        )

class AccessHistoryView(generics.ListAPIView):
    """
    Allow users to view the history of "who accessed my profile".
    """
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'standard_read'

    def get_queryset(self):
        return AuditLog.objects.filter(target_profile=self.request.user.profile).order_by('-timestamp')

class IdentitySnapshotListView(generics.ListAPIView):
    """
    Read-only endpoint for users to view their historical identity changes.
    """
    serializer_class = IdentitySnapshotSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="View Identity Snapshots",
        description="Returns a history of changes made to the user's atomic names."
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        # Only return snapshots for the currently authenticated user
        return IdentitySnapshot.objects.filter(profile__user=self.request.user).order_by('-created_at')
    
@extend_schema(
    summary="Change Account Password",
    description="Allows authenticated users to securely change their password.",
    request=ChangePasswordSerializer,
    responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT}
)
class ChangePasswordView(APIView):
    '''
    verifies old password before applying the new one
    '''
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, *args, **kwargs):
        serializer = ChangePasswordSerializer(data=request.data)
        
        if serializer.is_valid():
            user = request.user
            old_password = serializer.validated_data.get("old_password")
            new_password = serializer.validated_data.get("new_password")

            # verify old password
            if not user.check_password(old_password):
                return Response(
                    {"error": "Security Alert: Incorrect old password."}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # strength validators
            try:
                validate_password(new_password, user)
            except ValidationError as e:
                return Response({"error": list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)

            # save new password
            user.set_password(new_password)
            user.save()
            
            return Response({"message": "Password updated successfully."}, status=status.HTTP_200_OK)
            
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@extend_schema(
    summary="System Health Check",
    description="Deep health check for Load Balancers. Verifies DB and Redis connectivity.",
    responses={
        200: OpenApiTypes.OBJECT,
        503: OpenApiTypes.OBJECT
    }
)
class HealthCheckView(APIView):
    """
    No authentication required. Used by Docker/K8s/DigitalOcean to check if the app is truly alive.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        health_status = {"status": "healthy", "database": "unknown", "redis": "unknown"}
        status_code = status.HTTP_200_OK

        # Check PostgreSQL Database
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            health_status["database"] = "ok"
        except Exception as e:
            health_status["database"] = "failed"
            health_status["status"] = "unhealthy"
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE

        # Check Redis Cache
        try:
            cache.set("health_ping", "pong", timeout=5)
            if cache.get("health_ping") == "pong":
                health_status["redis"] = "ok"
            else:
                raise Exception("Redis cache miss on ping")
        except Exception as e:
            health_status["redis"] = "failed"
            health_status["status"] = "unhealthy"
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE

        return Response(health_status, status=status_code)









