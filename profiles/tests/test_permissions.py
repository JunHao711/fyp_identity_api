from django.test import TestCase, override_settings
from django.contrib.auth.models import User, AnonymousUser
from profiles.models import Profile
from profiles.permissions import IsContextAllowed
from rest_framework.test import APIRequestFactory

# We lock down the allowed IPs for testing predictability
TEST_ALLOWED_IPS = ['192.168.1.100', '10.0.0.5']

@override_settings(ALLOWED_LEGAL_IPS=TEST_ALLOWED_IPS)
class ABACPermissionTests(TestCase):
    
    def setUp(self):
        self.factory = APIRequestFactory()
        self.permission = IsContextAllowed()
        
        # Setup Users
        self.owner = User.objects.create_user(username='owner', password='123')
        self.stranger = User.objects.create_user(username='stranger', password='123')
        self.admin = User.objects.create_superuser(username='admin', password='123')
        self.anonymous = AnonymousUser()
        
        # Setup Target Object
        self.target_profile = Profile.objects.create(user=self.owner)

    def _make_request(self, user, context_scope, ip_address='127.0.0.1', spoofed_ip=None):
        """
        Helper method to construct a barebones HTTP request for permission testing.
        Simulates what the ContextMiddleware and Django would inject.
        """
        headers = {'REMOTE_ADDR': ip_address}
        if spoofed_ip:
            # Simulate a hacker trying to spoof the X-Forwarded-For header
            headers['HTTP_X_FORWARDED_FOR'] = spoofed_ip
            
        request = self.factory.get('/', **headers)
        request.user = user
        request.context_scope = context_scope
        return request

    # =========================================================================
    # 1. OWNER BYPASS TESTS
    # =========================================================================
    def test_owner_always_allowed_any_context(self):
        """Owner should be allowed to view their own profile regardless of IP or context."""
        request = self._make_request(self.owner, 'legal', ip_address='8.8.8.8') # Untrusted IP
        has_perm = self.permission.has_object_permission(request, None, self.target_profile)
        self.assertTrue(has_perm, "Owner was blocked from their own data.")

    # =========================================================================
    # 2. LEGAL CONTEXT (HIGH SECURITY) TESTS
    # =========================================================================
    def test_legal_context_blocks_non_admin(self):
        """A regular authenticated user cannot view another user's legal context."""
        request = self._make_request(self.stranger, 'legal', ip_address='192.168.1.100')
        has_perm = self.permission.has_object_permission(request, None, self.target_profile)
        self.assertFalse(has_perm, "Non-admin was allowed into legal context.")

    def test_legal_context_allows_admin_on_trusted_ip(self):
        """An admin on a whitelisted IP should be granted access."""
        request = self._make_request(self.admin, 'legal', ip_address='192.168.1.100')
        has_perm = self.permission.has_object_permission(request, None, self.target_profile)
        self.assertTrue(has_perm, "Admin on trusted IP was blocked.")

    def test_legal_context_blocks_admin_on_untrusted_ip(self):
        """An admin on a public WiFi (untrusted IP) MUST be blocked."""
        request = self._make_request(self.admin, 'legal', ip_address='203.0.113.1')
        has_perm = self.permission.has_object_permission(request, None, self.target_profile)
        self.assertFalse(has_perm, "Admin on untrusted IP bypassed the firewall.")

    def test_legal_context_defends_against_ip_spoofing(self):
        """
        If a hacker from 9.9.9.9 tries to spoof a trusted IP in the header, 
        django-ipware should strip it and block them.
        """
        # Hacker is on 9.9.9.9 but sends X-Forwarded-For: 192.168.1.100
        request = self._make_request(self.admin, 'legal', ip_address='9.9.9.9', spoofed_ip='192.168.1.100')
        has_perm = self.permission.has_object_permission(request, None, self.target_profile)
        self.assertFalse(has_perm, "IP Spoofing succeeded. Fix django-ipware configuration!")

    def test_legal_context_blocks_unresolvable_ip(self):
        """If the IP cannot be resolved at all, deny access by default."""
        request = self.factory.get('/') # No REMOTE_ADDR provided
        request.user = self.admin
        request.context_scope = 'legal'
        
        has_perm = self.permission.has_object_permission(request, None, self.target_profile)
        self.assertFalse(has_perm, "Unresolvable IP bypassed the firewall.")

    # =========================================================================
    # 3. PROFESSIONAL & SOCIAL CONTEXT (MEDIUM SECURITY) TESTS
    # =========================================================================
    def test_social_professional_allows_authenticated_users(self):
        """Any logged-in user can access social or professional contexts."""
        for scope in ['social', 'professional']:
            request = self._make_request(self.stranger, scope)
            has_perm = self.permission.has_object_permission(request, None, self.target_profile)
            self.assertTrue(has_perm, f"Authenticated user blocked from {scope} context.")

    def test_social_professional_blocks_anonymous_users(self):
        """Strangers without an account cannot view social/professional data."""
        for scope in ['social', 'professional']:
            request = self._make_request(self.anonymous, scope)
            has_perm = self.permission.has_object_permission(request, None, self.target_profile)
            self.assertFalse(has_perm, f"Anonymous user allowed into {scope} context.")

    # =========================================================================
    # 4. PUBLIC CONTEXT (LOW SECURITY) TESTS
    # =========================================================================
    def test_public_context_allows_anyone(self):
        """Public context should be accessible even to anonymous users."""
        request = self._make_request(self.anonymous, 'public')
        has_perm = self.permission.has_object_permission(request, None, self.target_profile)
        self.assertTrue(has_perm, "Anonymous user blocked from public context.")