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
    # timestamps for security auditing
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile: {self.user.username} ({self.id})"