from rest_framework import permissions

class IsContextAllowed(permissions.BasePermission):
    '''
    ABAC policy
    1. 'legal' context -> Only Admins or the Data Owner can view.
    2. 'social' context -> Authenticated users can view.
    3. 'public' context -> Everyone can view.
    '''

    def has_object_permission(self, request, view, obj):
        # get the context decision from middleware
        context = getattr(request,'context_scope','public')

        # rules define
        # LEGAL Context (High Security)
        if context == 'legal':
            # Allow if user is an Admin (is_staff) OR the owner of the profile
            return request.user.is_staff or obj.user == request.user
            
        # SOCIAL Context (Medium Security)
        if context == ['social', 'professional', 'religious']:
            # Allow any authenticated user (already checked by IsAuthenticated)
            # You could add logic here like: "Only friends can see social"
            return request.user.is_authenticated

        # PUBLIC Context (Low Security)
        # Always allow (the Serializer effectively hides data anyway)
        return True
