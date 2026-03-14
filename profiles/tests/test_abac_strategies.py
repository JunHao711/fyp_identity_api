import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

class TestABACDataMinimization:
    '''
    validate Strategy for data minimization
    test data showing in different context
    '''
    def test_owners_sees_everything(self, auth_client, test_profile):
        '''
        test 1: user access their own profiles should be shown all JSONB data and nric
        '''
        url = '/api/profiles/me/'
        response = auth_client.get(url)
        assert response.status_code == 200

        data = response.json()
        assert data['identity']['nric'] == '990101-14-5555'
        assert data['atomic_names'] is not None
        assert data['atomic_names']['given'] == 'Test'

    def test_social_context_strips_nric_and_names(self, auth_client, target_profile):
        '''
        test 2: normal user access other user profiles via social context
        '''
        url = f'/api/profiles/{target_profile.id}/'
        response = auth_client.get(url, HTTP_X_CONTEXT_IDENTITY='social')
        
        assert response.status_code == 200
        data = response.json()

        # should be not showing nric
        assert data['identity']['nric'] is None
        # should be not showing atomic_names
        assert data['atomic_names'] is None
        # should be showing nickname
        assert data['identity']['full_name'] == 'TG'
        # should be hide gender
        assert data['gender_info'] is None

    def test_admin_legal_context_gets_full_access(self, admin_client, target_profile):
        '''
        test 3: as Legal authority to access user data
        '''
        url = f'/api/profiles/{target_profile.id}/'

        response = admin_client.get(
            url, 
            HTTP_X_CONTEXT_IDENTITY='legal',
            REMOTE_ADDR='127.0.0.1' # simulate internal network
        )

        assert response.status_code == 200
        data = response.json()

        assert data['identity']['nric'] == '880202-10-1234'
        assert data['atomic_names'] is not None
        assert data['identity']['full_name'] == 'Target Guy'
    
    def test_normal_user_blocked_from_legal_context(self, auth_client, target_profile):
        '''
        test 4: normal user view other legal profile should be blocked
        '''
        url = f'/api/profiles/{target_profile.id}/'
        response = auth_client.get(url, HTTP_X_CONTEXT_IDENTITY='legal')
        assert response.status_code == 403
        assert response.json()['error_code'] == 'access_forbidden'