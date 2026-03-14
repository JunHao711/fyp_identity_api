import pytest
from profiles.models import AuditLog

pytestmark = pytest.mark.django_db

class TestZeroTrustGuards:
    """
    check abac validation, ensure log all the unauthorized action
    """

    def test_unauthenticated_access_is_blocked_and_logged(self, api_client, target_profile):
        """
        test 1: unauthorize JWT user try to access other user's profile
        """
        url = f'/api/profiles/{target_profile.id}/'
        response = api_client.get(url)
        
        # should be 401
        assert response.status_code == 401
        assert response.json()['error_code'] == 'authentication_required'
        
        # should be log
        log = AuditLog.objects.first()
        assert log is not None
        assert log.status == 'BLOCKED'
        assert log.actor is None  # set None because guest
        assert 'authentication' in response.json()['error_code']

    def test_normal_user_legal_context_blocked_and_logged(self, auth_client, target_profile, test_user):
        """
        test 2: normal user pretend as legal authority for legal data
        """
        url = f'/api/profiles/{target_profile.id}/'
        # inject legal header
        response = auth_client.get(url, HTTP_X_CONTEXT_IDENTITY='legal')
        
        # should be 403
        assert response.status_code == 403
        assert response.json()['error_code'] == 'access_forbidden'
        
        # should be log
        log = AuditLog.objects.filter(actor=test_user).first()
        assert log is not None
        assert log.status == 'BLOCKED'
        assert log.context_accessed == 'legal'
        assert "Unauthorized Legal Access Attempt" in log.reason
        assert log.target_profile == target_profile

    def test_admin_untrusted_ip_blocked_and_logged(self, admin_client, target_profile, admin_user):
        """
        test 3: network fencing
        administrator has the highest privileges, 
        but access to public WiFi (not on the whitelist of IP addresses) 
        and is attempting to access sensitive data.    
        """
        url = f'/api/profiles/{target_profile.id}/'
        
        response = admin_client.get(
            url, 
            HTTP_X_CONTEXT_IDENTITY='legal',
            REMOTE_ADDR='203.0.113.55'  # untrust ip
        )
        
        # should be 403 even is admin
        assert response.status_code == 403
        
        # should be log
        log = AuditLog.objects.filter(actor=admin_user).first()
        assert log is not None
        assert log.status == 'BLOCKED'
        assert log.ip_address == '203.0.113.55'
        assert "Untrusted Network" in log.reason