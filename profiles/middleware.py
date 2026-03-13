from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from .models import ContextRule

class ContextMiddleware(MiddlewareMixin):
    '''
    Interceptor to fetch the header before the API view processes the request.
    '''

    def get_allowed_contexts(self):
        """
        Fetches active contexts from Redis Cache using O(1) sets.
        """
        allowed = cache.get('active_api_contexts')
        if allowed is None:
            # Query the DB, but cast to a SET for O(1) lookup performance
            allowed_qs = ContextRule.objects.filter(is_active=True).values_list('name', flat=True)
            allowed = set(allowed_qs)
            
            # DEFENSE IN DEPTH: Force 'public' to ALWAYS exist in the valid set.
            # Prevents catastrophic failure if an admin deletes the public rule.
            allowed.add('public')
            
            cache.set('active_api_contexts', allowed, 3600)
            
        return allowed

    def process_request(self, request):
        # OPTIMIZATION: Don't hit Redis or execute logic for static/media/admin routes
        if not request.path.startswith('/api/'):
            return None

        # Extract header
        context_header = request.headers.get('X-Context-Identity', 'public').lower()   

        # Dynamic DB Validation.
        active_contexts = self.get_allowed_contexts()
        if context_header not in active_contexts:
            context_header = 'public'   

        # Inject the validated context scope into the request object
        request.context_scope = context_header

        # Robust language context parsing
        raw_lang = request.headers.get('Accept-Language', 'en')
        # Handle complex headers like "zh-TW,zh;q=0.9,en-US;q=0.8" -> take the first block
        primary_lang = raw_lang.split(',')[0].strip().lower()
        
        # Ensure it has at least 2 chars, otherwise default to 'en'
        if len(primary_lang) >= 2 and primary_lang[:2].isalpha():
            request.context_lang = primary_lang[:2]
        else:
            request.context_lang = 'en'

        return None