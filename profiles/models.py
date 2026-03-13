from django.db import models
from django.conf import settings
import uuid
from django.utils.translation import gettext_lazy as _
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.contrib.postgres.indexes import GinIndex
from django.core.cache import cache
# Create your models here.

from django.core.cache import cache

class ContextRule(models.Model):
    """
    Database-driven rules engine for Context-Aware filtering.
    """
    name = models.CharField(max_length=50, unique=True, help_text="e.g., 'legal', 'social', 'gaming'")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, help_text="Disable to instantly block this context globally.")
    requires_authentication = models.BooleanField(default=False)
    requires_admin_network = models.BooleanField(default=False, help_text="Strict IP/Admin validation required.")
    
    # JSON array defining which fields are exposed. 
    # Use ["*"] for everything, or ["display_name", "avatar"] for social.
    allowed_fields = models.JSONField(default=list, help_text='List of allowed JSON keys. e.g., ["full_name", "nric"]')

    class Meta:
        verbose_name = "Context Rule"
        verbose_name_plural = "Context Rules"

    def __str__(self):
        status = "Active" if self.is_active else "Disabled"
        return f"{self.name.capitalize()} ({status})"

    def save(self, *args, **kwargs):
        """
        Cache Invalidation: Whenever a rule is updated in the Admin panel,
        we must instantly flush the cached context list to prevent serving stale rules.
        """
        cache.delete('active_api_contexts')
        super().save(*args, **kwargs)

class ContextScope(models.TextChoices):
    LEGAL = 'legal', _('Legal')
    SOCIAL = 'social', _('Social')
    PROFESSIONAL = 'professional', _('Professional')
    RELIGIOUS = 'religious', _('Religious')
    PUBLIC = 'public', _('Public (Default)')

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
    # national id
    nric = models.CharField(max_length=20, blank=True, help_text="National ID / Passport No.")
    # use for identify gender
    gender_identity = models.CharField(max_length=100, blank=True, help_text="e.g. Non-binary, Female, Male, Agender")
    show_gender_publicly = models.BooleanField(default=False)
    # timestamps for security auditing
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # check if complete onboarding process
    is_onboarded = models.BooleanField(default=False)

    class Meta:
        indexes = [
            GinIndex(fields=['atomic_names'], name='atomic_names_gin_idx'),
            GinIndex(fields=['preferences'], name='preferences_gin_idx'),
        ]

    def __str__(self):
        return f"Profile: {self.user.username} ({self.id})"

class ExternalLink(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='links')
    provider = models.CharField(max_length=50) 
    url = models.URLField()
    label = models.CharField(max_length=50, blank=True, help_text="Display text, e.g. 'My Portfolio'")  
    context_type = models.CharField(
        max_length=50,
        choices=ContextScope.choices,
        default=ContextScope.PUBLIC
    )

    def __str__(self):
        return f"{self.provider} ({self.context_type})"

class IdentitySnapshot(models.Model):
    """
    store a snapshot when edit atomic_names
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='history')
    
    # store current atomic_names
    snapshot_data = models.JSONField()
    
    # change reason
    change_reason = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True) 
    def __str__(self):
        return f"Snapshot {self.created_at.strftime('%Y-%m-%d')}"

class UserAvatar(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # relationship - one to many
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='avatars')
    # store context
    context_type = models.CharField(
        max_length=50,
        choices=ContextScope.choices,
        default=ContextScope.PUBLIC
        )
    
    image = models.ImageField(upload_to='avatars/')

    class Meta:
        unique_together = ('profile', 'context_type') # prevent two same context avatar data

    def __str__(self):
        return f"{self.profile.user.username} - {self.context_type}"
    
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

@receiver(pre_save, sender=Profile)
def create_identity_snapshot(sender, instance, **kwargs):
    """
    Before save profile, check if atomic_names changes 
    if yes, create a snaphot
    """
    # pass if new user pass
    if not instance.pk:
        return

    try:
        old_profile = Profile.objects.get(pk=instance.pk)
    except Profile.DoesNotExist:
        return

    # compare old profile with new one
    if old_profile.atomic_names != instance.atomic_names:
        reason = getattr(instance,'_change_reason','Profile Update')
        # if not same, create a snapshot
        IdentitySnapshot.objects.create(
            profile=instance,
            snapshot_data=old_profile.atomic_names,
            change_reason=reason
        )