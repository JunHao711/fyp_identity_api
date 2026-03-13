from django.test import TestCase
from django.contrib.auth.models import User
from profiles.models import Profile
from profiles.strategies import (
    ContextStrategyFactory, 
    LegalStrategy, 
    SocialStrategy, 
    ProfessionalStrategy, 
    ReligiousStrategy, 
    PublicStrategy
)

class MockRequest:
    """
    A lightweight mock of the Django HTTP Request object.
    Bypasses the DRF router and middleware for ultra-fast unit testing.
    """
    def __init__(self, user=None, context_scope='public', context_lang='en'):
        self.user = user
        self.context_scope = context_scope
        self.context_lang = context_lang

class StrategyUnitTests(TestCase):
    
    def setUp(self):
        # setup minimal database records needed for logic
        self.user = User.objects.create_user(username='ah_hao', email='ah_hao@limitless.com')
        self.profile = Profile.objects.create(
            user=self.user,
            atomic_names={
                "given": "Jun Hao",
                "family": "Lim",
                "nickname": "Ah Hao",
                "professional_alias": "J.H. Lim",
                "religious_name": "Brother",
                "native": {"zh": "林俊杰"}
            },
            preferences={
                "name_order": "given_first",
                "show_email_professional": True,
                "is_public_searchable": True
            },
            nric="990101-14-5555"
        )
        # dummy base data that would normally come from the DRF Serializer
        self.base_data = {"avatar_url": None, "links": [], "gender_info": None}

    def test_mask_email_logic(self):
        """Verify the email masking algorithm handles normal and edge cases."""
        request = MockRequest(user=self.user)
        strategy = PublicStrategy(self.profile, request, self.base_data)
        
        self.assertEqual(strategy.mask_email("john.doe@gmail.com"), "j****@gmail.com")
        self.assertEqual(strategy.mask_email("a@b.com"), "a****@b.com")
        self.assertEqual(strategy.mask_email("invalid_email_format"), "******")
        self.assertEqual(strategy.mask_email(None), "******")

    def test_name_order_preferences(self):
        """Verify get_latin_full_name respects the user's name_order preference."""
        request = MockRequest(user=self.user)
        strategy = PublicStrategy(self.profile, request, self.base_data)
        
        # Given first (Default in setup)
        self.assertEqual(strategy.get_latin_full_name(), "Jun Hao Lim")
        
        # Mutate to family first
        self.profile.preferences["name_order"] = "family_first"
        self.assertEqual(strategy.get_latin_full_name(), "Lim Jun Hao")

    def test_smart_name_language_resolution(self):
        """Verify get_smart_name resolves native script based on Accept-Language."""
        # Request Chinese
        request_zh = MockRequest(user=self.user, context_lang='zh')
        strategy_zh = LegalStrategy(self.profile, request_zh, self.base_data)
        self.assertEqual(strategy_zh.get_smart_name(), "林俊杰")
        
        # Request unsupported language (fallback to Latin)
        request_fr = MockRequest(user=self.user, context_lang='fr')
        strategy_fr = LegalStrategy(self.profile, request_fr, self.base_data)
        self.assertEqual(strategy_fr.get_smart_name(), "Jun Hao Lim")

    # ROUTING TESTS
    def test_strategy_factory_routing(self):
        """Ensure the factory returns the exact class required, with fallback."""
        self.assertEqual(ContextStrategyFactory.get_strategy('legal'), LegalStrategy)
        self.assertEqual(ContextStrategyFactory.get_strategy('social'), SocialStrategy)
        self.assertEqual(ContextStrategyFactory.get_strategy('professional'), ProfessionalStrategy)
        
        # Hacker attempts SQLi or random scope string
        self.assertEqual(ContextStrategyFactory.get_strategy('admin_override_drop_table'), PublicStrategy)

    # CONCRETE STRATEGY EXECUTION TESTS
    def test_professional_strategy_execution(self):
        """Verify Professional context uses alias and respects email toggle."""
        request = MockRequest(user=self.user, context_scope='professional')
        
        # with email exposed
        strategy = ProfessionalStrategy(self.profile, request, self.base_data)
        response = strategy.execute()
        self.assertEqual(response['identity']['full_name'], "J.H. Lim")
        self.assertEqual(response['email'], "ah_hao@limitless.com")
        self.assertIsNone(response['identity']['native_name'])
        
        # with email hidden
        self.profile.preferences["show_email_professional"] = False
        strategy_hidden = ProfessionalStrategy(self.profile, request, self.base_data)
        response_hidden = strategy_hidden.execute()
        self.assertEqual(response_hidden['email'], "a****@limitless.com")

    def test_social_strategy_execution(self):
        """Verify Social context forces nickname and strips preferences."""
        request = MockRequest(user=self.user, context_scope='social')
        strategy = SocialStrategy(self.profile, request, self.base_data)
        response = strategy.execute()
        
        self.assertEqual(response['identity']['full_name'], "Ah Hao")
        self.assertEqual(response['email'], "a****@limitless.com")
        self.assertEqual(response['preferences'], {}) # Must be empty for privacy

    def test_religious_strategy_execution(self):
        """Verify Religious context constructs specific title+family combination."""
        request = MockRequest(user=self.user, context_scope='religious')
        strategy = ReligiousStrategy(self.profile, request, self.base_data)
        response = strategy.execute()
        
        self.assertEqual(response['identity']['full_name'], "Brother Lim")

    def test_public_strategy_stealth_mode(self):
        """Verify Public context hides user entirely if is_public_searchable is False."""
        request = MockRequest(user=self.user, context_scope='public')
        
        # normal public
        strategy = PublicStrategy(self.profile, request, self.base_data)
        self.assertEqual(strategy.execute()['identity']['full_name'], "Jun Hao Lim")
        
        # stealth mode
        self.profile.preferences["is_public_searchable"] = False
        strategy_stealth = PublicStrategy(self.profile, request, self.base_data)
        self.assertEqual(strategy_stealth.execute()['identity']['full_name'], "Restricted User")