from rest_framework import permissions
from django.conf import settings

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')

    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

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
        context = getattr(request,'context_scope','public')
        user_ip = get_client_ip(request)

        # see own profile always true
        if user == target_profile.user:
            return True
        
        # LEGAL Context (High Security)
        # Rule: It must be "Admin" + must be secure network
        if context == 'legal':
            is_admin = user.is_staff
            is_secure_network = user_ip in settings.ALLOWED_LEGAL_IPS
            # Allow if user is an Admin (is_staff) OR the owner of the profile
            return is_admin and is_secure_network
            
        # Professional Context (Medium Security)
        # Rule: It must be Authenticated
        if context == 'Professional':
            # Allow any authenticated user (already checked by IsAuthenticated)
            # You could add logic here like: "Only friends can see social"
            return user.is_authenticated
        
        if context == 'social':
            return user.is_authenticated
        

        # PUBLIC Context (Low Security)
        # Always allow (the Serializer effectively hides data anyway)
        return True
