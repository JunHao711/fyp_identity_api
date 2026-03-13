from rest_framework import permissions
from django.conf import settings
from ipware import get_client_ip
import logging

logger = logging.getLogger(__name__)

class IsContextAllowed(permissions.BasePermission):
    '''
    ABAC policy
    1. 'legal' context -> Only Admins or the Data Owner can view.
    2. 'social' context -> Authenticated users can view.
    3. 'public' context -> Everyone can view.
    '''

    def has_object_permission(self, request, view, obj):
        # get all data from middleware
        user = request.user
        target_profile = obj
        context = getattr(request, 'context_scope', None) or request.headers.get('X-Context-Identity', 'public')

        # Owner always has full access to their own data
        if user == target_profile.user:
            return True
        
        # LEGAL Context (High Security)
        if context == 'legal':
            # 1. Check if user is an admin
            if not (user and user.is_staff):
                return False
            
            client_ip, is_routable = get_client_ip(request)

            if client_ip is None:
                logger.warning(f"ABAC Blocked: Unable to determine IP for user {user.username}")
                return False
            
            is_secure_network = client_ip in getattr(settings, 'ALLOWED_LEGAL_IPS', [])

            if not is_secure_network:
                logger.warning(f"ABAC Blocked: Admin {user.username} tried to access legal context from unauthorized IP: {client_ip}")
                return False
            
            return True
            
        # Professional Context (Medium Security)
        # Rule: It must be Authenticated
        if context in ['professional', 'social','religious']:
            return user and user.is_authenticated
        
        if context == 'public':
            return True

        return False
