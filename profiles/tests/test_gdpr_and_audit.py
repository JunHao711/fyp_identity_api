import pytest
from django.contrib.auth.models import User
from profiles.models import AuditLog

pytestmark = pytest.mark.django_db

class TestGDPRAuditEngine:
    """
    test gdpr portability, erasure and audit log trigger
    """

    def test_gdpr_data_export_and_audit(self, auth_client, test_user, test_profile):
        """
        test 1: export all data and audit log
        """
        url = '/api/profiles/export/'
        response = auth_client.get(url)

        assert response.status_code == 200
        data = response.json()

        # gdpr structure should be contain metadata, user_identity, audit_trail
        assert 'metadata' in data
        assert 'user_identity' in data
        assert 'audit_trail' in data
        
        # should be provide real nric
        assert data['user_identity']['nric'] == '990101-14-5555'

        # should be log
        export_log = AuditLog.objects.filter(actor=test_user, status='SUCCESS').last()
        assert export_log is not None
        assert 'GDPR Data Export' in export_log.reason

    def test_right_to_erasure_with_password(self, auth_client, test_user):
        """
        test 2: profile should be erasure
        """
        url = '/api/profiles/delete/'
        
        # if password not match, denied this action
        bad_response = auth_client.delete(url, data={'password': 'wrongpassword'}, format='json')
        assert bad_response.status_code == 403
        
        # if match, execute
        good_response = auth_client.delete(url, data={'password': 'password123'}, format='json')
        assert good_response.status_code == 204
        
        # user records should be deleted
        assert not User.objects.filter(id=test_user.id).exists()
        
        # the system should left the info even the user was erasure
        final_log = AuditLog.objects.filter(status='DELETED').first()
        assert final_log is not None
        assert final_log.actor is None  
        assert 'Right to Erasure' in final_log.reason

    def test_auth_login_signal_triggers_audit_log(self, api_client, test_user):
        """
        test 3: signals.py should be trigger
        """
        # user logged in
        is_logged_in = api_client.login(username=test_user.username, password='password123')
        assert is_logged_in is True
        
        # should be log
        login_log = AuditLog.objects.filter(actor=test_user, context_accessed='system').first()
        assert login_log is not None
        assert login_log.status == 'SUCCESS'
        assert 'successfully authenticated' in login_log.reason