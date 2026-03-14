import logging
from django.utils import timezone
from django.contrib.auth.models import User
from .models import AuditLog

logger = logging.getLogger('audit')

def generate_gdpr_export_sync(user_id):

    try:
        user = User.objects.get(id=user_id)
        # get profile
        profile = getattr(user, 'profile', None)
        if not profile:
            return None

        # extract avatars
        avatar_list = [
            {"context": a.context_type, "url": a.image.name}
            for a in profile.avatars.all() if a.image
        ]

        # extract exernal link
        links_list = [
            {
                "provider": link.provider,
                "url": link.url,
                "label": link.label,
                "context_type": link.context_type
            }
            for link in profile.links.all()
        ]

        # Extract audit log
        access_logs = list(AuditLog.objects.filter(target_profile=profile).values(
            'actor__username', 'context_accessed', 'status', 'timestamp', 'reason', 'trace_id', 'ip_address'
        ).order_by('-timestamp'))

        # time format
        for log in access_logs:
            log['timestamp'] = log['timestamp'].isoformat()

        # reconstruct data
        export_data = {
            "metadata": {
                "export_date": timezone.now().isoformat(),
                "compliance_standard": "GDPR Article 20 (Data Portability)",
                "data_controller": "LIMitless ID System"
            },
            "user_identity": {
                "internal_id": str(user.id),
                "username": user.username,
                "email": user.email,
                "profile_data": profile.atomic_names if isinstance(profile.atomic_names, dict) else {},
                "preferences": profile.preferences if isinstance(profile.preferences, dict) else {},
                "nric": profile.nric,
                "pronouns": profile.pronouns or 'Not Specified',
                "gender_identity": profile.gender_identity or 'Not Specified',
                "social_links": links_list,
                "avatars": avatar_list
            },
            "audit_trail": access_logs 
        }

        logger.info(f"GDPR Export generated for {user.username}")
        return export_data

    except Exception as e:
        logger.error(f"GDPR Export Failed for User ID {user_id}: {str(e)}")
        return None