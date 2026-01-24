from django.shortcuts import render
from rest_framework import status
from rest_framework import generics,permissions
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Profile, AuditLog
from .serializers import ProfileSerializer, RegisterSerializer, AuditLogSerializer
from .permissions import IsContextAllowed
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
import datetime
# Create your views here.


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [AllowAny] # allow strangers to use this 
    serializer_class = RegisterSerializer

# /me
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
    
    throttle_scope = 'sensitive_read'

    def get_object(self):
        '''
        ensure a user can only get their own profile
        '''
        return Profile.objects.get(user=self.request.user)

# 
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
        instance = self.get_object()
        serializer = self.get_serializer(instance)

        # Audit logging
        self._log_access(request, instance)

        return Response(serializer.data)
    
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

    
class ExportView(APIView):
    """
    Aggregates all data 
    """
    permission_classes = [permissions.IsAuthenticated]


    def get(self,request):
        user = request.user
        profile = user.profile

        avatar_list = []
        for a in profile.avatars.all():
            if a.image:
                avatar_list.append({
                    "context": a.context_type,
                    "url": request.build_absolute_uri(a.image.url)
                })

        access_logs = AuditLog.objects.filter(target_profile=profile).values(
            'actor__username', 'context_accessed', 'status', 'timestamp'
        ).order_by('-timestamp')[:50]

        export_data = {
            "metadata": {
                "export_date": datetime.now(), # You could use datetime.now() here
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
                "avatars": avatar_list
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
    
class AccessHistoryView(generics.ListAPIView):
    """
    Allow users to view the history of "who accessed my profile".
    """
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'standard_read'

    def get_queryset(self):
        return AuditLog.objects.filter(target_profile=self.request.user.profile).order_by('-timestamp')

