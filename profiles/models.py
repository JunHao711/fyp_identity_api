from django.db import models
from django.conf import settings
import uuid
from django.utils.translation import gettext_lazy as _
from django.contrib.postgres.indexes import GinIndex
from django.core.cache import cache

# context class that allow admin to manage the context data
class ContextRule(models.Model):
    """
    Database-driven rules engine. 
    Refactored to only handle the absolute ON/OFF state of a context.
    """

    # store context name
    name = models.CharField(max_length=50, unique=True, help_text="e.g., 'legal', 'social', 'professional'")
    # optional description
    description = models.TextField(blank=True)
    # False to deactive certain context
    is_active = models.BooleanField(default=True, help_text="Disable to instantly block this context globally.")

    class Meta:
        verbose_name = "Context Rule"
        verbose_name_plural = "Context Rules"
        

    def __str__(self):
        status = "Active" if self.is_active else "Disabled"
        return f"{self.name.lower()} ({status})"

    def save(self, *args, **kwargs):
        """
        Cache Invalidation: Flush cached context list when updated.
        """
        # Ensure name is always lowercase to prevent middleware matching errors
        self.name = self.name.lower()
        cache.delete('active_api_contexts')
        super().save(*args, **kwargs)

# An Enum class
class ContextScope(models.TextChoices):
    # Using constants for choices ensures type safety
    LEGAL = 'legal', _('Legal')
    SOCIAL = 'social', _('Social')
    PROFESSIONAL = 'professional', _('Professional')
    RELIGIOUS = 'religious', _('Religious')
    PUBLIC = 'public', _('Public (Default)')

# Core profile class 
class Profile(models.Model):
    id = models.UUIDField(
        primary_key=True, 
        default=uuid.uuid4, 
        editable=False
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='profile'
    )
    
    # Core JSONB Data Stores
    # Expected keys: {
    #     given, 
    #     family, 
    #     middle, 
    #     nickname, 
    #     professional_alias, 
    #     religious_name, 
    #     maiden_name, 
    #     gender,
    #     native(dict) 
    #     }
    atomic_names = models.JSONField(default=dict, blank=True)
    
    # Expected keys: { 
    #     preferred_locale, 
    #     timezone, 
    #     currency, 
    #     show_email_professional, 
    #     etc.
    # }
    preferences = models.JSONField(default=dict, blank=True)
    
    # Legal & Identity
    nric = models.CharField(max_length=20, blank=True, help_text="National ID / Passport No.")
    
    # KYC Trust Tier
    is_legal_verified = models.BooleanField(
        default=False, 
        help_text="If True, locks 'nric' and core legal names from standard user modification."
    )

    # Gender & Pronouns
    gender_identity = models.CharField(max_length=100, blank=True, help_text="e.g., Non-binary, Female, Male, Agender")
    pronouns = models.CharField(max_length=50, blank=True, help_text="e.g., he/him, they/them")
    show_gender_publicly = models.BooleanField(default=False)
    
    # System Flags
    is_onboarded = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            # GinIndex allows fast searching within the JSONB structures
            GinIndex(fields=['atomic_names'], name='atomic_names_gin_idx'),
            GinIndex(fields=['preferences'], name='preferences_gin_idx'),
        ]

    def __str__(self):
        return f"Profile: {self.user.username} ({self.id})"

# An external link class to store github, linkedin link etc
class ExternalLink(models.Model):
    """
    Social links and portfolios, segregated by context.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='links')
    provider = models.CharField(max_length=50, help_text="e.g., linkedin, github, discord") 
    url = models.URLField()
    label = models.CharField(max_length=50, blank=True, help_text="Display text, e.g. 'My Portfolio'")  
    context_type = models.CharField(
        max_length=50,
        choices=ContextScope.choices,
        default=ContextScope.PUBLIC # default public context
    )

    def __str__(self):
        return f"{self.provider} ({self.context_type})"

# An user avatar class to store different avatars based on the context
class UserAvatar(models.Model):
    """
    Multiple avatars for a single user, changing based on the context.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='avatars')
    context_type = models.CharField(
        max_length=50,
        choices=ContextScope.choices,
        default=ContextScope.PUBLIC # default public context
    )
    image = models.ImageField(upload_to='avatars/')

    class Meta:
        unique_together = ('profile', 'context_type') # one avatar only can have one context

    def __str__(self):
        return f"{self.profile.user.username} - {self.context_type}"

# An identity snapshot class to log the name changes records
class IdentitySnapshot(models.Model):
    """
    Audit trail for name changes (Crucial for Non-Repudiation / Legal Context).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='history')
    snapshot_data = models.JSONField(help_text="The atomic_names dict BEFORE the change.")
    change_reason = models.CharField(max_length=100, blank=True, help_text="e.g., Marriage, Correction, Alias Update")
    created_at = models.DateTimeField(auto_now_add=True) 

    def __str__(self):
        return f"Snapshot {self.profile.user.username} at {self.created_at.strftime('%Y-%m-%d')}"

# An audit log class to records which user accessed which profile and purpose
class AuditLog(models.Model):
    """
    Records which user accessed which profile under what context.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    target_profile = models.ForeignKey(Profile, on_delete=models.SET_NULL, null=True)
    path = models.CharField(max_length=255, null=True)
    trace_id = models.CharField(max_length=50, db_index=True, null=True) 
    ip_address = models.GenericIPAddressField(null=True)
    context_accessed = models.CharField(max_length=20)
    status = models.CharField(max_length=10)  
    timestamp = models.DateTimeField(auto_now_add=True)
    reason = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['trace_id']),
            models.Index(fields=['actor', 'status']),
        ]

    def __str__(self):
        actor_name = self.actor.username if self.actor else "Anonymous"
        target_name = self.target_profile.user.username if self.target_profile else "Deleted User"
        return f"{actor_name} accessed {target_name} [{self.context_accessed}]"

# An user consent to records the third party app that connected with user profiles
class UserConsent(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='consents')
    app_name = models.CharField(max_length=255)
    client_id = models.CharField(max_length=255) # system name
    scope = models.CharField(max_length=50) 
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # prevent same app with duplicate records
        unique_together = ('user', 'client_id', 'scope')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} granted {self.scope} to {self.app_name}"