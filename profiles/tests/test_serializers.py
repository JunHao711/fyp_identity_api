from django.test import TestCase
from django.contrib.auth.models import User
from profiles.models import Profile, ExternalLink, ContextScope
from profiles.serializers import ProfileSerializer, RegisterSerializer
from rest_framework.exceptions import ValidationError

class MockRequest:
    """
    Mock request object to pass into the serializer context.
    """
    def __init__(self, user=None, context_scope='public'):
        self.user = user
        self.context_scope = context_scope
        self.context_lang = 'en'
        
    def build_absolute_uri(self, url):
        return f"http://testserver{url}"

class SerializerValidationTests(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(username='serializer_test', email='test@test.com')
        self.profile = Profile.objects.create(
            user=self.user,
            atomic_names={"given": "Test", "family": "User"},
            gender_identity="Male",
            show_gender_publicly=False
        )

    # =========================================================================
    # 1. ATOMIC NAMES VALIDATION
    # =========================================================================
    def test_validate_atomic_names_requires_dict(self):
        """Ensure atomic_names rejects arrays or strings."""
        serializer = ProfileSerializer()
        with self.assertRaises(ValidationError) as context:
            serializer.validate_atomic_names(["given", "Test"])
        self.assertIn("must be a JSON object", str(context.exception))

    def test_validate_atomic_names_enforces_required_keys(self):
        """Ensure atomic_names mandates 'given' and 'family' keys."""
        serializer = ProfileSerializer()
        
        # Missing 'family'
        with self.assertRaises(ValidationError) as context:
            serializer.validate_atomic_names({"given": "Test"})
        self.assertIn("Missing required name field", str(context.exception))
        
        # Valid
        valid_data = {"given": "Test", "family": "User", "nickname": "T"}
        self.assertEqual(serializer.validate_atomic_names(valid_data), valid_data)

    # =========================================================================
    # 2. UPDATE LOGIC (RELATED MODELS & EMAIL)
    # =========================================================================
    def test_update_modifies_user_email_safely(self):
        """Verify updating email on the ProfileSerializer successfully updates the User model."""
        request = MockRequest(user=self.user)
        serializer = ProfileSerializer(
            instance=self.profile, 
            data={"email": "new_email@test.com"}, 
            partial=True,
            context={'request': request}
        )
        
        self.assertTrue(serializer.is_valid())
        serializer.save()
        
        # Re-fetch user from DB to confirm it updated the related Auth model
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "new_email@test.com")

    def test_update_prevents_duplicate_email(self):
        """Verify the serializer throws a ValidationError if the new email is taken."""
        # Create a second user holding the target email
        User.objects.create_user(username='other_guy', email='taken@test.com')
        
        request = MockRequest(user=self.user)
        serializer = ProfileSerializer(
            instance=self.profile, 
            data={"email": "taken@test.com"}, 
            partial=True,
            context={'request': request}
        )
        
        # The validation should fail at the is_valid/save level
        # Note: Your current code does this validation inside update() instead of validate_email().
        # So we must call save() to trigger it.
        self.assertTrue(serializer.is_valid())
        with self.assertRaises(ValidationError) as context:
            serializer.save()
        
        self.assertIn("already in use by another account", str(context.exception))

    def test_update_rebuilds_external_links(self):
        """Verify the 'Delete-and-Create' strategy for nested links works."""
        # 1. Seed an existing link
        ExternalLink.objects.create(profile=self.profile, provider="github", url="http://old.com")
        self.assertEqual(self.profile.links.count(), 1)
        
        # 2. Submit new links payload
        new_links = [
            {"provider": "linkedin", "url": "http://linkedin.com", "context_type": "professional"},
            {"provider": "twitter", "url": "http://twitter.com", "context_type": "social"}
        ]
        
        request = MockRequest(user=self.user)
        serializer = ProfileSerializer(
            instance=self.profile, 
            data={"links": new_links}, 
            partial=True,
            context={'request': request}
        )
        
        self.assertTrue(serializer.is_valid())
        serializer.save()
        
        # 3. Assert old link is dead, and exactly two new ones exist
        self.assertEqual(self.profile.links.count(), 2)
        self.assertTrue(self.profile.links.filter(provider="linkedin").exists())
        self.assertFalse(self.profile.links.filter(provider="github").exists())

    # =========================================================================
    # 3. GENDER PRIVACY LOGIC (get_gender_info)
    # =========================================================================
    def test_gender_info_privacy_rules(self):
        """Verify the complex privacy logic governing gender visibility."""
        serializer = ProfileSerializer()
        
        # Scenario A: Data Owner requesting (Should always see)
        request_owner = MockRequest(user=self.user, context_scope='public')
        serializer.context['request'] = request_owner
        self.assertIsNotNone(serializer.get_gender_info(self.profile))
        
        # Scenario B: Stranger requesting Public context (Hidden by default)
        stranger = User.objects.create_user(username='stranger')
        request_stranger = MockRequest(user=stranger, context_scope='public')
        serializer.context['request'] = request_stranger
        self.assertIsNone(serializer.get_gender_info(self.profile))
        
        # Scenario C: Stranger requesting Social context (Visible)
        request_stranger_social = MockRequest(user=stranger, context_scope='social')
        serializer.context['request'] = request_stranger_social
        self.assertIsNotNone(serializer.get_gender_info(self.profile))
        
        # Scenario D: Owner toggles 'show_gender_publicly'
        self.profile.show_gender_publicly = True
        self.profile.save()
        serializer.context['request'] = request_stranger # Re-test Public
        self.assertIsNotNone(serializer.get_gender_info(self.profile))

    # =========================================================================
    # 4. REGISTRATION TRANSACTION
    # =========================================================================
    def test_register_serializer_creates_atomic_profile(self):
        """Ensure the custom create() method safely wraps user and profile creation."""
        payload = {
            "username": "new_user_123",
            "password": "SecurePassword123",
            "email": "new@domain.com"
        }
        
        serializer = RegisterSerializer(data=payload)
        self.assertTrue(serializer.is_valid())
        
        new_user = serializer.save()
        
        # Verify Auth User
        self.assertEqual(new_user.username, "new_user_123")
        self.assertTrue(new_user.check_password("SecurePassword123"))
        
        # Verify Profile was auto-generated via Transaction
        self.assertTrue(hasattr(new_user, 'profile'))
        self.assertEqual(new_user.profile.atomic_names, {})