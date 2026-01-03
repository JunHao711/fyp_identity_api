from django.utils.deprecation import MiddlewareMixin

class ContextMiddleware(MiddlewareMixin):
    '''
    A interceptor to fetch the header before 
    the view processes the request
    '''

    ALLOWED_CONTEXTS = ['legal','social','public']

    def process_request(self,request):
        # extract header
        context_header = request.headers.get('X-Context-Identity', 'public').lower()   

        # validate context
        # if the users send the wrong context, we force it to public
        if context_header not in self.ALLOWED_CONTEXTS:
            context_header = 'public'   

        # Inject the request object, attach 'context_scope' to the request
        request.context_scope = context_header

        return None  