from django.test import TestCase
from django.contrib.auth.models import User
from profiles.models import Profile, ContextRule, IdentitySnapshot, ContextScope
from django.core.cache import cache

class ContextRuleModelTests(TestCase):
    def setUp(self):
        # Ensure a clean cache slate before testing
        cache.clear()

    def test_saving_context_rule_clears_cache(self):
        """
        Verify that saving a ContextRule invalidates the 'active_api_contexts' cache key.
        """
        # manually set a dummy cache
        cache.set('active_api_contexts', ['public', 'social'])
        self.assertIsNotNone(cache.get('active_api_contexts'))

        # trigger the overridden save() method
        ContextRule.objects.create(name='gaming', is_active=True)

        # assert the cache was destroyed
        self.assertIsNone(cache.get('active_api_contexts'))

    def test_context_rule_string_representation(self):
        """Verify the __str__ method behaves correctly based on active status."""
        active_rule = ContextRule.objects.create(name='legal', is_active=True)
        disabled_rule = ContextRule.objects.create(name='legacy', is_active=False)

        self.assertEqual(str(active_rule), "Legal (Active)")
        self.assertEqual(str(disabled_rule), "Legacy (Disabled)")


class ProfileSignalTests(TestCase):
    def setUp(self):
        # Create a user and force the profile creation
        self.user = User.objects.create_user(username='ah_hao', password='password123')
        self.profile = Profile.objects.create(
            user=self.user,
            atomic_names={"given": "Jun Hao", "family": "Lim"}
        )

    def test_identity_snapshot_created_on_name_change(self):
        """
        Verify the pre_save signal creates an IdentitySnapshot ONLY when atomic_names change.
        """
        # 0 snapshots
        self.assertEqual(IdentitySnapshot.objects.count(), 0)

        # mutate the atomic_names
        self.profile.atomic_names = {"given": "Jun Hao", "family": "Lim", "nickname": "Ah Hao"}
        self.profile._change_reason = "Added a nickname"
        self.profile.save()

        # verify snapshot was created
        self.assertEqual(IdentitySnapshot.objects.count(), 1)
        snapshot = IdentitySnapshot.objects.first()
        
        # verify the snapshot holds the OLD data, not the new data
        self.assertEqual(snapshot.snapshot_data, {"given": "Jun Hao", "family": "Lim"})
        self.assertEqual(snapshot.change_reason, "Added a nickname")

    def test_snapshot_ignored_on_other_field_changes(self):
        """
        Verify the pre_save signal does NOT create a snapshot if atomic_names is untouched.
        """
        self.assertEqual(IdentitySnapshot.objects.count(), 0)

        # Change something completely unrelated
        self.profile.nric = "123456"
        self.profile.save()

        # Still 0 snapshots
        self.assertEqual(IdentitySnapshot.objects.count(), 0)

    def test_profile_string_representation(self):
        """Verify the __str__ method returns the expected string."""
        expected_str = f"Profile: ah_hao ({self.profile.id})"
        self.assertEqual(str(self.profile), expected_str)