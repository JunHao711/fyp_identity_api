import logging
import uuid
from django.utils.deprecation import MiddlewareMixin
from ipware import get_client_ip
from django.conf import settings

logger = logging.getLogger('audit') # log for audit

class ContextAuditMiddleware(MiddlewareMixin):
    def process_request(self, request):
        '''
        when request come in, set up context and telemetry. 
        '''
        # only handle path with /api/
        if not request.path.startswith('/api/'):
            return None

        # generate a trace id for logging
        request.trace_id = str(uuid.uuid4())

        # extract and validate context
        allowed_contexts = getattr(settings, 'ALLOWED_API_CONTEXTS', {'public'})
        raw_context = request.headers.get('X-Context-Identity', 'public').lower()
        request.context_scope = raw_context if raw_context in allowed_contexts else 'public'

        # get client ip for legal audit
        client_ip, _ = get_client_ip(request)
        request.client_ip = client_ip or '0.0.0.0'

        logger.info(
            f"[TRACE:{request.trace_id}] INBOUND: {request.method} {request.path} | "
            f"Context: {request.context_scope} | IP: {client_ip}"
        )

        # intercept language
        accept_lang = request.headers.get('Accept-Language', 'en')
        request.context_lang = accept_lang.split(',')[0].split('-')[0][:2].lower()

        return None

    def process_response(self, request, response):

        if hasattr(request, 'trace_id'):
            response['X-Trace-ID'] = request.trace_id
        return response