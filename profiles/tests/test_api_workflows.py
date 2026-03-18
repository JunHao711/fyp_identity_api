import pytest
from django.contrib.auth.models import User
from profiles.models import Profile, ExternalLink, IdentitySnapshot
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

class TestAPIWorkflows:
    """
    validate user from register until complete onboarding
    """

    @pytest.fixture
    def fresh_user_client(self, db):
        """
        create a new user
        """
        user = User.objects.create_user(username='newbie', email='newbie@example.com', password='pwd')
        client = APIClient()
        client.force_authenticate(user=user)
        return client, user

    def test_lazy_profile_retrieval(self, fresh_user_client):
        """
        test 1: the system should return a empty profile for new user not raise error
        """
        client, user = fresh_user_client
        response = client.get('/api/profiles/me/')

        assert response.status_code == 200
        data = response.json()

        # the new user should be not onboard yet
        assert data['is_onboarded'] is False
        assert data['email'] == 'newbie@example.com'
        
        # the new user should be empty profiles
        assert data['atomic_names'] == {}

    def test_full_onboarding_flow_and_snapshot(self, fresh_user_client):
        """
        test 2: complete onboard to test JSON payload, testing and audit log trigger
        """
        client, user = fresh_user_client
        
        # payload of frontend sent 
        payload = {
            "atomic_names": {
                "given": "Jun Hao",
                "family": "Lim",
                "professional_alias": "J.H. Code"
            },
            "preferences": {
                "timezone": "Asia/Kuala_Lumpur"
            },
            "identity": {
                "nric": "990101-14-5555",
                "full_name": "Jun Hao Lim"
            },
            "pronouns": "he/him",
            "links": [
                {"provider": "github", "url": "https://github.com/lim42", "context_type": "professional"},
                {"provider": "instagram", "url": "https://instagram.com/ahhao", "context_type": "social"}
            ],
            "change_reason": "Initial Onboarding Setup"
        }

        # send the response 
        response = client.put(
            '/api/profiles/me/', 
            data=payload, 
            format='json',
            HTTP_X_CONTEXT_IDENTITY='legal'  
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['is_onboarded'] is True
        assert data['identity']['full_name'] == 'Jun Hao Lim'
        assert data['pronouns'] == 'he/him'

        # check the links should be 2
        links_count = ExternalLink.objects.filter(profile__user=user).count()
        assert links_count == 2

        # check if identitysnapshot catch the data change ?
        snapshots = IdentitySnapshot.objects.filter(profile__user=user)
        assert snapshots.count() == 1
        assert snapshots.first().change_reason == "Initial Onboarding Setup"
        # since the profile changes, so the first snapshot should be empty
        assert snapshots.first().snapshot_data == {}