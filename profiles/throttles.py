from rest_framework.throttling import UserRateThrottle

class ContextAwareThrottle(UserRateThrottle):
    """
    Custom throttle that:
    1. Bypasses limits if the user is accessing their OWN profile (owner bypass).
    2. Adjusts limits dynamically based on the 'X-Context-Identity' header.
    """
    
    # Default scope to prevent initialization errors
    scope = 'user' 

    def allow_request(self, request, view):
        # --- A. Owner Bypass Logic (Prevent locking yourself out) ---
        if request.user.is_authenticated:
            # Get the target ID from the URL (e.g., /api/profiles/<id>/)
            target_id = view.kwargs.get('id')
            
            # Case 1: No ID in URL (e.g., /api/profiles/me/)
            # APIViews don't have 'action', so we rely on the absence of 'id'.
            if not target_id:
                return True
            
            # Case 2: ID exists in URL (e.g., /api/profiles/<uuid>/)
            # Check if the ID matches the currently logged-in user.
            if str(target_id) == str(request.user.profile.id):
                return True

        # --- B. Dynamic Scoping based on Header ---
        # If it's not the owner, apply context throttling.
        context = request.headers.get('X-Context-Identity', 'public').lower()
        
        # Determine scope
        if context == 'legal':
            new_scope = 'context_legal'
        elif context in ['social', 'professional']:
            new_scope = 'context_social'
        else:
            new_scope = 'context_public'
            
        # Update scope and re-parse rate
        self.scope = new_scope
        self.rate = self.get_rate() 
        self.num_requests, self.duration = self.parse_rate(self.rate)

        # --- C. Standard Check ---
        return super().allow_request(request, view)