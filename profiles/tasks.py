from celery import shared_task
from django.contrib.auth.models import User
from .models import AuditLog
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)

@shared_task
def generate_gdpr_export(user_id):
    """
    Background worker task to aggregate all user data.
    Takes the heavy lifting off the HTTP request/response cycle.
    """
    try:
        logger.info(f"Starting async GDPR export for user_id: {user_id}")
        user = User.objects.get(id=user_id)
        profile = user.profile

        avatar_list = []
        for a in profile.avatars.all():
            if a.image:
                avatar_list.append({
                    "context": a.context_type,
                    "url": a.image.name  # Use path, as request context is missing in background
                })

        access_logs = list(AuditLog.objects.filter(target_profile=profile).values(
            'actor__username', 'context_accessed', 'status', 'timestamp'
        ).order_by('-timestamp'))

        # Convert datetimes to strings for JSON serialization
        for log in access_logs:
            log['timestamp'] = log['timestamp'].isoformat()

        export_data = {
            "metadata": {
                "export_date": datetime.now().isoformat(),
                "compliance": "GDPR Article 20"
            },
            "account": {
                "username": user.username,
                "email": user.email,
                "date_joined": user.date_joined.isoformat(),
                "last_login": user.last_login.isoformat() if user.last_login else None
            },
            "identity_profile": {
                "atomic_names": profile.atomic_names,
                "preferences": profile.preferences,
                "avatars": avatar_list
            },
            "access_history": access_logs
        }

        # Dump to JSON
        json_data = json.dumps(export_data, indent=4)

        # ---------------------------------------------------------
        # REAL WORLD BEHAVIOR: 
        # Here, you would use django-storages (boto3) to upload this 
        # json_data to your DigitalOcean Spaces (S3) bucket as a .json file,
        # generate a presigned URL valid for 24 hours, and send an email 
        # to user.email via SendGrid/AWS SES.
        # ---------------------------------------------------------
        
        logger.info(f"GDPR Export completed for {user.username}. File ready for S3 upload.")
        
        # Simulating the work being done
        return f"Successfully generated GDPR package for {user.username}"

    except Exception as e:
        logger.error(f"Failed to generate GDPR export for user {user_id}: {str(e)}")
        raise e