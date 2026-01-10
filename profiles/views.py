from django.shortcuts import render
from rest_framework import status
from rest_framework import generics,permissions
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Profile, AuditLog
from .serializers import ProfileSerializer, RegisterSerializer
from .permissions import IsContextAllowed
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
# Create your views here.

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [AllowAny] # allow strangers to use this 
    serializer_class = RegisterSerializer

class ProfileView(generics.RetrieveUpdateAPIView):
    '''
    This endpoints handle GET and PUT requests for a user profile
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

class ProfileDetailView(generics.RetrieveUpdateAPIView):
    '''
    View any profile by id (e.g., /api/profiles/<uuid>/)
    '''
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        IsContextAllowed
        ]
    lookup_field = 'id'

    def retrieve(self, request, *args, **kwargs):
        # standard logic first
        response = super().retrieve(request, *args, **kwargs)

        # If we reach here, it means Permission Checks passed (Status = SUCCESS)
        # Get the context from the request (injected by middleware)
        context = getattr(request, 'context_scope', 'public')
        target_profile = self.get_object()
        # Write to Audit Log
        # Only log 'sensitive' access (e.g., Legal) to save database space, 
        # OR log everything for full security. Let's log 'legal' requests.
        if request.user != target_profile.user:
            AuditLog.objects.create(
                actor=request.user,
                target_profile=self.get_object(),
                context_accessed=context,
                status="SUCCESS"
            )
            
        return response
    
class ExportView(APIView):
    """
    Aggregates all data 
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self,request):
        user = request.user
        profile = user.profile

        access_logs = AuditLog.objects.filter(target_profile=profile).values(
            'actor__username', 'context_accessed', 'status', 'timestamp'
        ).order_by('-timestamp')[:50]

        export_data = {
            "metadata": {
                "export_date": "2026-01-09", # You could use datetime.now() here
                "request_id": str(request.auth), # The token ID used
                "compliance": "GDPR Article 20"
            },
            "account": {
                "username": user.username,
                "email": user.email,
                "date_joined": user.date_joined,
                "last_login": user.last_login
            },
            "identity_profile": {
                "atomic_names": profile.atomic_names,
                "preferences": profile.preferences,
                "avatar_url": request.build_absolute_uri(profile.avatar.url) if profile.avatar else None
            },
            "access_history": list(access_logs)
        }
        
        return Response(export_data)
    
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