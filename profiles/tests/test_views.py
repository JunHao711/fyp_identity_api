from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.contrib.auth.models import User
from profiles.models import Profile, ContextRule, AuditLog
from django.core.cache import cache
from unittest.mock import patch

class ViewIntegrationTests(APITestCase):
    
    def setUp(self):
        # 1. Nuke the Redis cache
        cache.clear()
        
        # 2. Seed Database-Driven Context Rules
        ContextRule.objects.create(name='public', is_active=True)
        ContextRule.objects.create(name='social', is_active=True)
        ContextRule.objects.create(name='legal', is_active=True, requires_admin_network=True)

        # 3. Setup Users & Explicitly Create Profiles
        self.owner = User.objects.create_user(username='ah_hao', password='StrongPassword123!', email='ah_hao@limitless.com')
        self.owner_profile = Profile.objects.create(
            user=self.owner,
            atomic_names={"given": "Jun Hao", "family": "Lim", "nickname": "Ah Hao"},
            nric="990101-14-5555"
        )
        
        self.stranger = User.objects.create_user(username='stranger', password='StrongPassword123!', email='stranger@danger.com')
        self.stranger_profile = Profile.objects.create(user=self.stranger)

        # 4. Setup API Clients
        self.unauth_client = APIClient()
        
        self.owner_client = APIClient()
        self.owner_client.force_authenticate(user=self.owner)
        
        self.stranger_client = APIClient()
        self.stranger_client.force_authenticate(user=self.stranger)

    # =========================================================================
    # 1. CORE PROFILE VIEWS & CACHING
    # =========================================================================
    def test_profile_view_sets_vary_header_and_cache(self):
        """Verify the 'Vary' header is injected and Redis caches the response."""
        response = self.owner_client.get('/api/profiles/me/', HTTP_X_CONTEXT_IDENTITY='social')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Crucial for CDN/Browser caching to not mix up contexts
        self.assertIn('X-Context-Identity', response['Vary']) 
        
        # Verify Redis caught the data
        cache_key = f"profile_data_{self.owner_profile.id}_context_social"
        self.assertIsNotNone(cache.get(cache_key))

    def test_profile_detail_triggers_audit_log(self):
        """When viewing someone else's profile, an AuditLog must be generated."""
        target_url = f'/api/profiles/{self.owner_profile.id}/'
        
        response = self.stranger_client.get(target_url, HTTP_X_CONTEXT_IDENTITY='public')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        log = AuditLog.objects.filter(actor=self.stranger, target_profile=self.owner_profile).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.context_accessed, 'public')

    # =========================================================================
    # 2. SEARCH & HISTORY VIEWS
    # =========================================================================
    def test_search_view_excludes_self(self):
        """Ensure the search endpoint works but doesn't return the searcher."""
        response = self.owner_client.get('/api/profiles/search/?search=stranger')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Because we added global pagination, data is inside 'results'
        results = response.data['results']
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['username'], 'stranger')

    def test_access_history_pagination(self):
        """Verify the audit history endpoint returns paginated data."""
        # Create a dummy log
        AuditLog.objects.create(actor=self.stranger, target_profile=self.owner_profile, context_accessed='public', status='SUCCESS')
        
        response = self.owner_client.get('/api/profiles/me/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('count', response.data)
        self.assertIn('results', response.data)
        self.assertEqual(len(response.data['results']), 1)

    # =========================================================================
    # 3. ASYNC TASKS & GDPR VIEWS
    # =========================================================================
    @patch('profiles.views.generate_gdpr_export.delay')
    def test_export_view_triggers_celery_task(self, mock_celery_delay):
        """
        Mocks the Celery worker to verify the endpoint dispatches the job
        and instantly returns 202 Accepted without blocking.
        """
        response = self.owner_client.get('/api/profiles/export/')
        
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data['status'], 'processing')
        
        # Assert that the celery task was actually called with the correct user ID
        mock_celery_delay.assert_called_once_with(self.owner.id)

    def test_delete_view_requires_valid_password(self):
        """GDPR Right to Erasure must strictly validate the password payload."""
        # 1. Invalid Password
        response_fail = self.owner_client.delete('/api/profiles/delete/', {"password": "WrongPassword!"})
        self.assertEqual(response_fail.status_code, status.HTTP_403_FORBIDDEN)
        
        # 2. Valid Password
        response_success = self.owner_client.delete('/api/profiles/delete/', {"password": "StrongPassword123!"})
        self.assertEqual(response_success.status_code, status.HTTP_204_NO_CONTENT)
        
        # 3. Assert User is completely purged
        self.assertFalse(User.objects.filter(username='ah_hao').exists())

    def test_change_password_endpoint(self):
        """Ensure users can change their password securely."""
        payload = {
            "old_password": "StrongPassword123!",
            "new_password": "NewStrongPassword456!"
        }
        response = self.owner_client.put('/api/profiles/me/change-password/', payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify the database hash updated
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password("NewStrongPassword456!"))

    # =========================================================================
    # 4. INFRASTRUCTURE VIEWS
    # =========================================================================
    def test_health_check_endpoint(self):
        """Verify the health check endpoint returns 200 when DB and Redis are up."""
        response = self.unauth_client.get('/api/profiles/health/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['database'], 'ok')
        self.assertEqual(response.data['redis'], 'ok')