from django.db import models
from django.conf import settings
import uuid
# Create your models here.

class Profile(models.Model):
    # use UUID instead of ID to enhance security
    id = models.UUIDField(
        primary_key=True, 
        default=uuid.uuid4, # uuid v4
        editable=False
        )
    # Link to the Django Auth User (contains username/password/email)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='profile'
        )
    # store ALL name parts here: given, family, middle, nickname, native_script, etc
    atomic_names = models.JSONField(default=dict, blank=True)
    # Stores user settings like "preferred_locale" or "show_nickname_to_public"
    preferences = models.JSONField(default=dict, blank=True)
    # Media images
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    avatar_social = models.ImageField(upload_to='avatars/social/', blank=True, null=True)
    avatar_professional = models.ImageField(upload_to='avatars/professional/', blank=True, null=True)
    avatar_legal = models.ImageField(upload_to='avatars/legal/', blank=True, null=True)
    
    # timestamps for security auditing
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile: {self.user.username} ({self.id})"
    
class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Who performed the action?
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    
    # Whose profile was accessed?
    target_profile = models.ForeignKey(Profile, on_delete=models.SET_NULL, null=True)
    
    # What context did they ask for? (legal, social, public)
    context_accessed = models.CharField(max_length=20)
    
    # Was it successful?
    status = models.CharField(max_length=10)  # "SUCCESS" or "DENIED"
    
    # Timestamp
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.actor} accessed {self.target_profile} [{self.context_accessed}]"    