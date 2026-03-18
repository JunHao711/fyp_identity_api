from django.db import transaction, connection
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import generics, permissions, status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, inline_serializer
from drf_spectacular.types import OpenApiTypes
from .models import Profile, AuditLog, IdentitySnapshot, UserConsent
from .serializers import (
    ProfileSerializer, 
    RegisterSerializer,
    AuditLogSerializer, 
    IdentitySnapshotSerializer,
    UserConsentSerializer
)
from .permissions import IsContextAllowed
from .services import generate_gdpr_export_sync 
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView
from django.conf import settings
from rest_framework.authtoken.models import Token
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework_simplejwt.authentication import JWTAuthentication

# swagger header definition to aceept X-Context_Identity
CONTEXT_HEADER_PARAM = OpenApiParameter(
    name='X-Context-Identity',
    type=OpenApiTypes.STR,
    location=OpenApiParameter.HEADER,
    description="Context scope (legal, social, professional, religious, public).",
    required=False,
)

# Google login
class GoogleLoginView(SocialLoginView):
    '''
    the core of google api
    '''
    adapter_class = GoogleOAuth2Adapter # OAuth provider
    callback_url = settings.GOOGLE_CALLBACK_URL # configuration should match with google
    client_class = OAuth2Client #OAuth2 Client

class RegisterView(generics.CreateAPIView):
    '''
    create a new user
    before save, trigger signal to create a new profile
    '''
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def perform_create(self, serializer):
        with transaction.atomic():
            serializer.save()

@extend_schema_view(
    get=extend_schema(parameters=[CONTEXT_HEADER_PARAM]),
    put=extend_schema(parameters=[CONTEXT_HEADER_PARAM]),
)
class ProfileView(generics.RetrieveUpdateAPIView):
    """
    User profile
    """
    serializer_class = ProfileSerializer
    authentication_classes = [JWTAuthentication, TokenAuthentication, SessionAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        '''
        fetch current user profile
        if without, create a new one
        '''
        profile, created = Profile.objects.get_or_create(
            user=self.request.user,
            defaults={
                'atomic_names': {}, 
                'preferences': {}
            }
        )
        if created:
            print(f"Created a new profile for {self.request.user.email}")
        
        return profile
    
    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response['Vary'] = 'X-Context-Identity, Accept-Language'
        return response
    
class ProfileDetailView(generics.RetrieveAPIView):
    """
    View other user profile and trigger audit log
    """
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsContextAllowed]
    lookup_field = 'id'

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # if user view other user, record audit log
        if request.user != instance.user:
            AuditLog.objects.create(
                actor=request.user,
                target_profile=instance,
                path=request.path,
                trace_id=getattr(request, 'trace_id', None),
                context_accessed=getattr(request, 'context_scope', 'public'),
                status='SUCCESS',
                ip_address=getattr(request, 'client_ip', None)
            )
        return super().retrieve(request, *args, **kwargs)

class AccessHistoryView(generics.ListAPIView):
    """
    Only authenticated user can view their own access 
    history to check Who view my profiles
    """
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AuditLog.objects.filter(target_profile=self.request.user.profile).order_by('-timestamp')

class ExportView(APIView):
    """
    GDPR Right to data portability
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(summary="GDPR Data Export")
    def get(self, request):
        data = generate_gdpr_export_sync(request.user.id)
        if data:
            AuditLog.objects.create(
                actor=request.user,
                target_profile=request.user.profile,
                trace_id=getattr(request, 'trace_id', 'export-ops'),
                path=request.path,
                context_accessed='legal',
                reason='User triggered GDPR Data Export',
                status='SUCCESS',
                ip_address=getattr(request, 'client_ip', '0.0.0.0')
            )
            return Response(data, status=status.HTTP_200_OK)
        return Response({"error": "Export failed"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DeleteView(APIView):
    """
    GDPR Right to Erasure
    """
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        user = request.user

        # check the user has set password ?
        if user.has_usable_password():
            password = request.data.get("password")
            if not password or not user.check_password(password):
                return Response({"error": "Invalid password."}, status=status.HTTP_403_FORBIDDEN)

        AuditLog.objects.create(
            actor=None,
            target_profile=None,
            trace_id=getattr(request, 'trace_id', 'delete-ops'),
            path=request.path,
            context_accessed='system',
            reason=f'User {user.username} exercised Right to Erasure.',
            status='DELETED',
            ip_address=getattr(request, 'client_ip', '0.0.0.0')
        )
        
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class IdentitySnapshotListView(generics.ListAPIView):
    """
    GDPR transparency
    record identity snapshot history
    """
    serializer_class = IdentitySnapshotSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="View Identity Snapshots",
        description="Returns a history of changes made to the user's atomic names."
    )
    def get_queryset(self):
        # only allow view own snapshot
        return IdentitySnapshot.objects.filter(
            profile__user=self.request.user
        ).order_by('-created_at')

class HealthCheckView(APIView):
    """
    Check the system health
    """
    throttle_classes = []
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        health = {"status": "healthy", "database": "unknown"}
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            health["database"] = "ok"
            return Response(health)
        except Exception:
            return Response({"status": "unhealthy"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request):
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")
        user = request.user

        if not user.check_password(old_password):
            return Response({"error": "Incorrect old password."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            validate_password(new_password, user)
            user.set_password(new_password)
            user.save()
            return Response({"message": "Password updated."})
        except ValidationError as e:
            return Response({"error": list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)
    
class UserConsentViewSet(viewsets.ModelViewSet):
    """
    handle third party app consent approval records
    """
    serializer_class = UserConsentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # only allow view own consent list
        return UserConsent.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class DeveloperKeyView(APIView):
    '''
    Generate developer api key
    '''
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # get current api
        try:
            token = Token.objects.get(user=request.user)
            return Response({"api_key": token.key, "created": token.created})
        except Token.DoesNotExist:
            return Response({"api_key": None})

    def post(self, request):
        # generate or reset api key
        Token.objects.filter(user=request.user).delete() # delete old if exist
        token = Token.objects.create(user=request.user)  # generate new one
        return Response({"api_key": token.key, "created": token.created})

