from rest_framework.views import exception_handler
from django.utils import timezone
from .models import AuditLog, Profile

def custom_exception_handler(exc, context):
    # call DRF exception handler to first check error
    # contain status_code and data
    response = exception_handler(exc, context)

    # fetch context request for trace id and client ip
    request = context.get('request')

    # extract trace id
    trace_id = getattr(request, 'trace_id', 'no-trace-id')
    # extract client ip
    client_ip = getattr(request, 'client_ip', request.META.get('REMOTE_ADDR', '0.0.0.0'))

    # if error
    if response is not None:
        # extract the error message
        detail = response.data

        # default reason text
        reason_text = "Action prohibited"
        
        # because response.data is not fixed format
        # it may contain dict, list or str
        # if contain dict
        if isinstance(detail, dict):
            reason_text = str(detail.get('detail', detail.get('reason', reason_text)))
        # if contain list or str
        elif isinstance(detail, (list, str)):
            reason_text = str(detail)
        
        # if 403 or 401, record in audit log
        # 401 - unauthenticed 
        # 403 - authenticed but no access right
        if response.status_code in [401, 403]:
            
            # try to fetch target profile because if user is authenticated, should have their own profile
            target_p = None
            view = context.get('view')

            # fetch from url to get id 
            if view and hasattr(view, 'kwargs') and 'id' in view.kwargs:
                try:
                    target_p = Profile.objects.get(id=view.kwargs['id'])
                except Exception:
                    pass

            if not target_p and request.user and request.user.is_authenticated:
                try:
                    target_p = request.user.profile
                except Exception:
                    pass

            # record in AuditLog
            AuditLog.objects.create(
                actor=request.user if request.user and request.user.is_authenticated else None,
                target_profile=target_p,
                trace_id=trace_id,
                path=request.path,
                context_accessed=getattr(request, 'context_scope', 'unknown'),
                reason=reason_text[:200],
                status='BLOCKED',  
                ip_address=client_ip
            )

        # standarize response data
        custom_data = {
            "request_id": trace_id,
            "timestamp": timezone.now().isoformat(),
            "status_code": response.status_code,
            "error_code": _get_error_code(response.status_code),
            "message": _get_custom_message(response.status_code),
            "details": response.data
        }

        response.data = custom_data

    return response

def _get_error_code(status_code):
    mapping = {
        400: "validation_failed",
        401: "authentication_required",
        403: "access_forbidden",
        404: "resource_not_found",
        429: "request_limit_exceeded", 
    }
    return mapping.get(status_code, "server_error")

def _get_custom_message(status_code):
    mapping = {
        401: "Identity verification failed. Please provide a valid JWT token.",
        403: "ABAC Policy: Your current context/identity does not permit this action.",
        404: "The resource you are looking for has vanished into thin air.",
    }
    return mapping.get(status_code, "An unexpected error occurred.")