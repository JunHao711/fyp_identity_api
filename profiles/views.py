from django.shortcuts import render
from rest_framework import generics,permissions
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Profile, AuditLog
from .serializers import ProfileSerializer, RegisterSerializer
from .permissions import IsContextAllowed
from django.contrib.auth.models import User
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
