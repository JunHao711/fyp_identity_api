from django.db.models.signals import pre_save, post_save
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.contrib.auth.models import User
from allauth.socialaccount.models import SocialAccount
from .models import Profile, IdentitySnapshot, AuditLog

# trigger when user save profile to log if user change their atomic names
@receiver(pre_save, sender=Profile) 
def create_identity_snapshot(sender, instance, **kwargs):
    """
    Signal hook: Whenever atomic_names changes, record the OLD data in IdentitySnapshot.
    """
    if not instance.pk:
        return

    try:
        old_profile = Profile.objects.get(pk=instance.pk)
    except Profile.DoesNotExist:
        return

    if old_profile.atomic_names != instance.atomic_names:
        reason = getattr(instance, '_change_reason', 'Profile Update')
        IdentitySnapshot.objects.create(
            profile=instance,
            snapshot_data=old_profile.atomic_names,
            change_reason=reason
        )

# trigger after a User model created, auto create a profile for user
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    for standard email registration
    """
    # created is true mean create a new 
    # created is false mean update the exist one
    if created:
        Profile.objects.get_or_create(user=instance)

# trigger when user login via google, social account created and auto fill their info
@receiver(post_save, sender=SocialAccount)
def map_social_data(sender, instance, created, **kwargs):
    """
    when logged in by google, create an Social Account and auto fill your google email and name
    """
    if created and instance.provider == 'google':
        user = instance.user
        profile, _ = Profile.objects.get_or_create(user=user)
        data = instance.extra_data
        
        # auto map google name and email to JSONB
        if not profile.atomic_names:
            profile.atomic_names = {
                "given": data.get('given_name', ''),
                "family": data.get('family_name', ''),
                "full": data.get('name', '')
            }
        
        # auto sync google picture
        google_picture = data.get('picture')
        if google_picture:
            if not isinstance(profile.preferences,dict):
                profile.preferences = {}
            profile.preferences['social_avatar_url'] = google_picture
        
        profile.save()

# trigger when user log in
@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    '''
    when user logged in, log in audit
    '''
    
    ip_address = '0.0.0.0'
    trace_id = 'system-auth'
    path = 'unknown'

    # try to fetch request data
    if request:
        ip_address = getattr(request, 'client_ip', request.META.get('REMOTE_ADDR', '0.0.0.0'))
        trace_id = getattr(request, 'trace_id', 'auth-' + str(user.id))
        path = request.path

    # fetch user profile to prevent user not complate onboarding
    target_p = None
    try:
        target_p = user.profile
    except getattr(Profile, 'DoesNotExist', Exception):
        pass

    AuditLog.objects.create(
        actor=user,
        target_profile=target_p,
        trace_id=trace_id,
        path=path,
        context_accessed='system',
        reason='User successfully authenticated and logged in.',
        status='SUCCESS',
        ip_address=ip_address
    )






