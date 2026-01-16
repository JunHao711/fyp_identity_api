from rest_framework.throttling import UserRateThrottle

class ContextAwareThrottle(UserRateThrottle):
    """
    dynamically adjusted based on the value of X-Context-Identity in the Header
    """
    def get_rate(self):
        return super().get_rate()

    def allow_request(self, request, view):
        # get context header
        context = request.headers.get('X-Context-Identity', 'public').lower()
        
        # check context scope
        if context == 'legal':
            self.scope = 'context_legal' # High
        elif context in ['social', 'professional']:
            self.scope = 'context_social' # Medium
        else:
            self.scope = 'context_public' # Low
            
        # load rate ('10/m', '100/m' etc.)
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)

        return super().allow_request(request, view)