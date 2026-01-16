from rest_framework.views import exception_handler
from rest_framework.response import Response
from datetime import datetime
from .models import AuditLog, Profile

def custom_exception_handler(exc, context):
    # Call DRF's default exception handler first to get the standard response
    response = exception_handler(exc, context)

    # If response is None, it means it's a generic Python error (like 500 server error)
    # We let Django handle 500s normally (or you can catch them here too)
    
    if response is not None:

        request = context.get('request')
        view = context.get('view')

        # records only when 403 and authenticated user
        if response.status_code == 403 and request.user.is_authenticated:
            target_id = view.kwargs.get('id') or view.kwargs.get('pk')
            target_profile = None

            if target_id:
                target_profile = Profile.objects.filter(id=target_id).first()
            
            context_scope = getattr(request,'context_scope','unknown')

            AuditLog.objects.create(
                actor=request.user,
                target_profile=target_profile,
                context_accessed = context_scope,
                status='DENIED'
            )
        
        # Create our custom structure
        custom_data = {
            "status_code": response.status_code,
            "error_code": "api_error", # Default code
            "message": "An error occurred.",
            "details": response.data,
            "timestamp": datetime.now().isoformat()
        }

        # Customize based on status code
        if response.status_code == 400:
            custom_data['error_code'] = "validation_error"
            custom_data['message'] = "Invalid input data."
        
        elif response.status_code == 401:
            custom_data['error_code'] = "authentication_failed"
            custom_data['message'] = "Please login to proceed."

        elif response.status_code == 403:
            custom_data['error_code'] = "permission_denied"
            custom_data['message'] = "You do not have permission to perform this action."

        elif response.status_code == 404:
            custom_data['error_code'] = "not_found"
            custom_data['message'] = "The requested resource was not found."

        # Replace the original data with our custom data
        response.data = custom_data

    return response