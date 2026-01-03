from django.shortcuts import render
from rest_framework import generics,permissions
from rest_framework.response import Response
from .models import Profile
from .serializers import ProfileSerializer

# Create your views here.
class ProfileView(generics.RetrieveUpdateAPIView):
    '''
    This endpoints handle GET and PUT requests for a user profile
    it automatically uses your 'ContextAware' serializer
    '''
    serializer_class = ProfileSerializer
    # Only authenticated users can access this endpoint
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        '''
        ensure a user can only get their own profile
        '''
        return Profile.objects.get(user=self.request.user)

