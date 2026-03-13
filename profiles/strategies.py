class BaseProfileStrategy:
    '''
    Handles the common fetching user, preferences, languages
    provide helper method for concrete strategies
    '''

    def __init__(self, instance, request, base_data):
        self.instance = instance
        self.request = request
        self.base_data = base_data

        # identity details
        self.user = instance.user # the user who owns the profile
        self.request_user = getattr(request, 'user', None) # user making the request
        self.names = instance.atomic_names or {}
        self.prefs = instance.preferences or {}
        self.requested_lang = getattr(request, 'context_lang', 'en')

        # check if the requester is the owner or an admin
        self.is_owner = (self.request_user == self.user) or (self.request_user and self.request_user.is_staff)

    def get_latin_full_name(self):
        """
        Reconstructs Latin name based on user preference.
        """
        if self.prefs.get('name_order') == 'family_first':
            return f"{self.names.get('family', '')} {self.names.get('given', '')}".strip()
        return f"{self.names.get('given', '')} {self.names.get('family', '')}".strip()

    def get_smart_name(self):
        """
        Returns native script if available and requested, else Latin.
        """
        native_dict = self.names.get('native', {})
        if isinstance(native_dict, dict) and self.requested_lang in native_dict:
            return native_dict[self.requested_lang]
        return self.get_latin_full_name()

    def mask_email(self, email):
        """
        Masks email for privacy (e.g., j****@gmail.com).
        """
        if email and '@' in email:
            try:
                name_part, domain = email.split('@', 1)
                return f"{name_part[0]}****@{domain}"
            except Exception:
                return "******"
        return "******"

    def build_response(self, display_name, native_display, email_display, nric_display, returned_prefs):
        """
        Template method that ensures the exact JSON structure is returned 
        regardless of which strategy is executed.
        """
        return {
            "id": str(self.instance.id),
            "username": self.user.username,
            "email": email_display,
            "context_type": getattr(self.request, 'context_scope', 'public'),
            "atomic_names": self.names if self.is_owner else None,
            "identity": {
                "full_name": display_name,
                "native_name": native_display,
                "honorifics": self.names.get('honorifics', '') if self.is_owner else "",
                "nric": nric_display
            },
            "gender_info": self.base_data.get('gender_info'),
            "links": self.base_data.get('links'),
            "preferences": returned_prefs if self.is_owner else {},
            "avatar": self.base_data.get('avatar_url'),
            "created_at": self.instance.created_at
        }

    def execute(self):
        """
        Must be overridden by concrete strategies.
        """
        raise NotImplementedError("Subclasses must implement execute()")


class LegalStrategy(BaseProfileStrategy):
    """
    Verification, Government, Contracts. Shows EVERYTHING.
    """
    def execute(self):

        if not self.is_owner:
            return PublicStrategy(self.instance, self.request, self.base_data).execute()
        
        native_dict = self.names.get('native', {})
        return self.build_response(
            display_name=self.get_latin_full_name(),
            native_display=native_dict.get(self.requested_lang) if isinstance(native_dict, dict) else None,
            email_display=self.user.email,
            nric_display=self.instance.nric,
            returned_prefs=self.prefs
        )


class ProfessionalStrategy(BaseProfileStrategy):
    """
    Business, Resume, LinkedIn. Polished & International.
    """
    def execute(self):
        display_name = self.names.get('professional_alias') or self.get_latin_full_name()
        
        show_email = self.prefs.get('show_email_professional', True)

        if self.is_owner or show_email:
            email_display = self.user.email
        else:
            email_display = self.mask_email(self.user.email)
        
        return self.build_response(
            display_name=display_name,
            native_display=None,
            email_display=email_display,
            nric_display=None,
            returned_prefs=self.prefs
        )


class SocialStrategy(BaseProfileStrategy):
    """
    Chat apps, Forums. Casual. Masks Email.
    """
    def execute(self):
        display_name = self.names.get('nickname') or self.get_latin_full_name()
        email_display = self.user.email if self.is_owner else self.mask_email(self.user.email)
        return self.build_response(
            display_name=display_name,    
            native_display=None,
            email_display=email_display,
            nric_display=None,
            returned_prefs={} # Hide preferences in social context
        )


class ReligiousStrategy(BaseProfileStrategy):
    """
    Church/Temple. Specific Religious Identity.
    """
    def execute(self):
        rel_name = self.names.get('religious_name')
        display_name = f"{rel_name} {self.names.get('family', '')}" if rel_name else self.get_smart_name()
        
        return self.build_response(
            display_name=display_name,
            native_display=None,
            email_display="******",
            nric_display=None,
            returned_prefs=self.prefs
        )


class PublicStrategy(BaseProfileStrategy):
    """
    Default fallback. Maximum privacy.
    """
    def execute(self):
        
        if not self.is_owner and not self.prefs.get('is_public_searchable', True):
            display_name = "Restricted User"
        else:
            display_name = self.get_latin_full_name()

        email_display = self.user.email if self.is_owner else "******"

        return self.build_response(
            display_name=display_name,
            native_display=None,
            email_display=email_display,
            nric_display=None,
            returned_prefs={}
        )


class ContextStrategyFactory:
    """
    Factory pattern to instantly route the request to the correct strategy.
    O(1) lookup instead of an if/else chain.
    """
    _strategies = {
        'legal': LegalStrategy,
        'professional': ProfessionalStrategy,
        'social': SocialStrategy,
        'religious': ReligiousStrategy,
        'public': PublicStrategy,
    }

    @classmethod
    def get_strategy(cls, scope):
        # Default to PublicStrategy if some hacker sends an unknown scope
        return cls._strategies.get(scope, PublicStrategy)