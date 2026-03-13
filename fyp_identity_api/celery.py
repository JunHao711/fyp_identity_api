import os
from celery import Celery


os.environ.setdefault(
    'DJANGO_SETTINGS_MODULE', 
    'fyp_identity_api.settings'
    )

# create celery instance
app = Celery('fyp_identity_api')

app.config_from_object(
    'django.conf:settings',
    namespace='CELERY'
    )

app.autodiscover_tasks()