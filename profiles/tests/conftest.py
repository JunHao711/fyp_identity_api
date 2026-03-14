import pytest
from rest_framework.test import APIClient
from django.contrib.auth.models import User
from profiles.models import Profile

@pytest.fixture
def api_client():
    ''' simulate API client provide GET POST PUT DELETE'''
    return APIClient()

@pytest.fixture
def test_user(db):
    ''' 
    db parameter to allow connect db
    create a testing user account 
    '''
    return User.objects.create_user(
        username='testuser', 
        email='test@example.com', 
        password='password123'
    )

@pytest.fixture
def test_profile(db, test_user):
    '''
    db parameter to allow connect db
    update the profile for the testing account
    '''
    profile = test_user.profile
    profile.atomic_names = {'given': 'Test', 'family': 'User', 'full': 'Test User'}
    profile.preferences = {'timezone': 'Asia/Kuala_Lumpur'}
    profile.nric = '990101-14-5555'
    profile.is_onboarded = True
    profile.save()
    return profile

@pytest.fixture
def auth_client(api_client, test_user):
    '''force_authenticate to allow the testing account to authenticate any incoming request'''
    api_client.force_authenticate(user=test_user)
    return api_client


@pytest.fixture
def target_user(db):
    ''' create second user testing account '''
    return User.objects.create_user(
        username='targetuser', 
        email='target@example.com', 
        password='password123'
    )

@pytest.fixture
def target_profile(db, target_user):
    profile = target_user.profile
    profile.atomic_names = {'given': 'Target', 'family': 'Guy', 'nickname': 'TG'}
    profile.nric = '880202-10-1234'
    profile.save()
    return profile

@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        username='admin', 
        email='admin@example.com', 
        password='adminpassword'
    )

@pytest.fixture
def admin_client(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    return api_client