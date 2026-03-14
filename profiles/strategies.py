class BaseProfileStrategy:
    '''
    The core engine for Context-Aware Identity.
    '''

    def __init__(self, instance, request, base_data):
        self.instance = instance
        self.request = request
        self.base_data = base_data

        # Identity Details
        self.user = instance.user 
        self.request_user = getattr(request, 'user', None) 
        self.names = instance.atomic_names if isinstance(instance.atomic_names, dict) else {}
        self.prefs = instance.preferences if isinstance(instance.preferences, dict) else {}
        self.requested_lang = getattr(request, 'context_lang', 'en')

        # check you are owner or admin
        self.is_self = (self.request_user == self.user)
        self.is_admin = (self.request_user and self.request_user.is_staff)
        self.has_full_access = self.is_self or self.is_admin

    def get_latin_full_name(self, include_middle=False):
        """
        Reconstructs Latin name. 
        """
        given = self.names.get('given', '')
        middle = self.names.get('middle', '') if include_middle else ''
        family = self.names.get('family', '')
        
        parts = []

        if self.prefs.get('name_order') == 'family_first':
            parts = [family, middle, given]
        else:
            parts = [given, middle, family]
            
        return " ".join([p for p in parts if p]).strip()

    def get_smart_name(self):
        """
        Returns native script if available and requested, else standard Latin.
        """
        native_dict = self.names.get('native')
        
        if isinstance(native_dict, dict) and self.requested_lang in native_dict:
            return native_dict[self.requested_lang]
        return self.get_latin_full_name(include_middle=False)

    def mask_email(self, email):
        """
        Masks email for privacy like j****@gmail.com
        """
        if email and '@' in email:
            try:
                name_part, domain = email.split('@', 1)
                return f"{name_part[0]}****@{domain}"
            except Exception:
                return "******"
        return "******"

    def build_response(self, display_name, native_display, email_display, nric_display, 
                       show_pronouns=False, show_gender=False, returned_prefs=None):
        """
        If you are the Owner, you see everything. 
        If not, the Strategy dictates exactly what is stripped away.
        """
        # Admin or Owner gets the full dict, others get empty dict
        safe_prefs = returned_prefs if self.has_full_access else (returned_prefs or {})

        # Handle maiden names / previous names for legal audits
        maiden_name = self.names.get('maiden_name', '') if self.has_full_access or getattr(self, '_is_legal_context', False) else ""

        return {
            "id": str(self.instance.id),
            "username": self.user.username,
            "email": email_display,
            "context_type": getattr(self.request, 'context_scope', 'public'),
            "is_onboarded": self.instance.is_onboarded,
            
            # Only owner sees the raw data building blocks
            "atomic_names": self.names if self.has_full_access else None,
            
            "identity": {
                "full_name": display_name,
                "native_name": native_display,
                "maiden_name": maiden_name, 
                "honorifics": self.names.get('honorifics', '') if self.has_full_access else "",
                "nric": self.instance.nric if self.has_full_access else nric_display
            },
            
            "pronouns": self.instance.pronouns if (show_pronouns or self.has_full_access) else None,
            "gender_info": self.base_data.get('gender_info') if (show_gender or self.has_full_access) else None,
            
            "links": self.base_data.get('links', []),
            "preferences": safe_prefs,
            "avatar": self.base_data.get('avatar_url'),
            "created_at": self.instance.created_at
        }

    def execute(self):
        raise NotImplementedError("Subclasses must implement execute()")

class LegalStrategy(BaseProfileStrategy):
    """
    used for KYC, Contracts, Government. 
    """
    def execute(self):
        # if not owner and not admin, go to Public instantly.
        if not self.has_full_access:
            return PublicStrategy(self.instance, self.request, self.base_data).execute()
        
        self._is_legal_context = True # for maiden_name exposure
        native_dict = self.names.get('native', {})

        return self.build_response(
            display_name=self.get_latin_full_name(include_middle=True), # Must be exact
            native_display=native_dict.get(self.requested_lang) if isinstance(native_dict, dict) else None,
            email_display=self.user.email,
            nric_display=self.instance.nric,
            show_pronouns=False, # Law doesn't care about preferred pronouns, only legal gender
            show_gender=True,    
            returned_prefs=self.prefs
        )


class ProfessionalStrategy(BaseProfileStrategy):
    """
    used for LinkedIn, Freelance, Corporate. Polished, anti-discrimination layer.
    """
    def execute(self):
        # Use alias if exists, otherwise normal name (No middle name)
        display_name = self.names.get('professional_alias') or self.get_latin_full_name()
        
        show_email = self.prefs.get('show_email_professional', True)
        email_display = self.user.email if (self.has_full_access or show_email) else self.mask_email(self.user.email)
        
        return self.build_response(
            display_name=display_name,
            native_display=None, # Keep it clean and international
            email_display=email_display,
            nric_display=None,
            show_pronouns=True,  # Common in modern professional profiles
            show_gender=False,   # Strip gender to prevent recruitment bias
            returned_prefs=self.prefs if self.has_full_access else {'timezone': self.prefs.get('timezone')} # Expose only timezone for scheduling
        )


class SocialStrategy(BaseProfileStrategy):
    """
    used for Gaming, Discord, Forums. High anti-doxxing protection.
    """
    def execute(self):
        display_name = self.names.get('nickname') or self.get_latin_full_name()
        email_display = self.user.email if self.has_full_access else self.mask_email(self.user.email)
        
        return self.build_response(
            display_name=display_name,    
            native_display=None,
            email_display=email_display,
            nric_display=None,
            show_pronouns=True,
            show_gender=False, # Online, nobody knows you're a dog
            returned_prefs={} 
        )


class ReligiousStrategy(BaseProfileStrategy):
    """
    used for Church, Temple, Community. Exposes religious names and gender for seating/roles.
    """
    def execute(self):
        rel_name = self.names.get('religious_name')
        # e.g., "Brother Lim" or "Sister Mary"
        display_name = f"{rel_name} {self.names.get('family', '')}".strip() if rel_name else self.get_smart_name()
        
        return self.build_response(
            display_name=display_name,
            native_display=None,
            email_display=self.user.email if self.has_full_access else "******",
            nric_display=None,
            show_pronouns=False,
            show_gender=True, # Critical for many religious rituals
            returned_prefs={}
        )


class PublicStrategy(BaseProfileStrategy):
    """
    used for Default fallback. Zero-Trust. Absolute minimum footprint.
    """
    def execute(self):
        if not self.has_full_access and not self.prefs.get('is_public_searchable', True):
            display_name = "Restricted User"
        else:
            display_name = self.get_latin_full_name()

        return self.build_response(
            display_name=display_name,
            native_display=None,
            email_display=self.user.email if self.has_full_access else "******",
            nric_display=None,
            show_pronouns=False,
            show_gender=False,
            returned_prefs={}
        )


class ContextStrategyFactory:
    """
    Factory routing.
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
        return cls._strategies.get(scope, PublicStrategy)