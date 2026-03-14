from rest_framework import permissions, exceptions
import logging
from django.conf import settings

logger = logging.getLogger('audit')

class IsContextAllowed(permissions.BasePermission):
    '''
    When a current user want to access other profiles
    verify the context, their identity, ip
    '''
    def has_object_permission(self, request, view, obj):
        user = request.user
        context = request.context_scope

        obj_owner = getattr(obj, 'user', None) 
        if not obj_owner and hasattr(obj, 'profile'):
            obj_owner = obj.profile.user

        is_owner = (user.is_authenticated and obj.user == user)

        # GDPR: Data Subject Access Rights
        if is_owner:
            return True

        # 2. LEGAL Context 
        if context == 'legal':
            # should be staff or authenticated
            if not (user.is_authenticated and user.is_staff):
                self._log_and_raise(request, "Unauthorized Legal Access Attempt")
            
            # check the ALLOWED_LEGAL_IPS
            if request.client_ip not in getattr(settings, 'ALLOWED_LEGAL_IPS', []):
                self._log_and_raise(request, f"Untrusted Network for Legal Context: {request.client_ip}")
            
            return True

        # SOCIAL / PROFESSIONAL / RELIGIOUS Context
        if context in ['social', 'professional', 'religious']:
            if not user.is_authenticated:
                self._log_and_raise(request, f"Authentication required for {context} context")
            
            return True

        # PUBLIC Context
        if context == 'public':
            return True

        return False

    def _log_and_raise(self, request, reason):
        logger.warning(
            f"[TRACE:{getattr(request, 'trace_id', 'N/A')}] PERMISSION DENIED: "
            f"User:{request.user} | Reason:{reason} | Path:{request.path}"
        )
        # Throw an exception, which will be handled by exception_handler.py
        raise exceptions.PermissionDenied(detail={"reason": reason, "trace_id": getattr(request, 'trace_id', None)})