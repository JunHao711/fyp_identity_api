from rest_framework import serializers
from .models import Profile

class ProfileSerializer(serializers.Serializer):
    class Meta:
        model = Profile
        fields = 'all'
    
    def validate(self, attrs):
        return super().validate(attrs)