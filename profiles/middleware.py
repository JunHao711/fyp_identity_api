from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from .models import ContextRule

class ContextMiddleware(MiddlewareMixin):
    '''
    Interceptor to fetch the header before the view processes the request.
    '''

    def get_allowed_contexts(self):
        """
        Fetches active contexts from Redis/Memory Cache. 
        """
        allowed = cache.get('active_api_contexts')
        if allowed is None:
            # Pluck only the 'name' column as a flat list for active rules
            allowed = list(ContextRule.objects.filter(is_active=True).values_list('name', flat=True))
            # Cache it for 1 hour (3600 seconds)
            cache.set('active_api_contexts', allowed, 3600)
        return allowed

    def process_request(self, request):
        # extract header
        context_header = request.headers.get('X-Context-Identity', 'public').lower()   

        # dynamic DB Validatio. If the user sends a wrong or deactivated context, force it to 'public'
        active_contexts = self.get_allowed_contexts()
        if context_header not in active_contexts:
            context_header = 'public'   

        # inject the request object
        request.context_scope = context_header

        # language context
        lang_header = request.headers.get('Accept-Language', 'en').lower()
        request.context_lang = lang_header[:2].lower()

        return None