from rest_framework import serializers
from .models import Profile
from django.contrib.auth.models import User

# register
class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['username', 'password']

    password = serializers.CharField(write_only=True) # true for prevent password return to frontend

    def create(self, validated_data):
        # Create the Auth User
        user = User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password']
        )
        
        # Create the Profile automatically
        # We start with empty JSON. The user will PUT data later.
        Profile.objects.create(user=user, atomic_names={})
        
        return user
    
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = [
            'id', 'user_id', 'atomic_names', 'preferences', 'avatar', 'avatar_social', 'avatar_professional', 'avatar_legal','updated_at'
        ]
        read_only_fields = [
            'id','user_id','updated_at'
        ]
    
    def validate_atomic_names(self,value):
        '''
        Check that the JSON data has at least the minimum required fields
        dont want to save empty dict or random keys

        :param self: Description
        :param value: Description
        '''

        # check if it is a dictionary 
        if not isinstance(value,dict):
            raise serializers.ValidationError("atomic_names must be a JSON object.")

        # check for required keys, set given name and family name as mandatory
        required_keys = ['given','family']
        missing_keys = [key for key in required_keys if key not in value]

        if missing_keys:
            raise serializers.ValidationError(f"Missing required name field:{', '.join(missing_keys)}")

        return value
    
    def to_representation(self, instance):
        request = self.context.get('request') # get request
        user = getattr(request, 'user', None) # who from request
        # user = instance.user
        scope = getattr(request, 'context_scope', 'public') # what context from request
        
        # Get Inputs 
        requested_lang = getattr(request, 'context_lang', 'en')
        names = instance.atomic_names or {}
        prefs = instance.preferences or {}

        #
        selected_avatar = instance.avatar

        if scope == 'social' and instance.avatar_social:
            selected_avatar = instance.avatar_social
            
        elif scope == 'professional' and instance.avatar_professional:
            selected_avatar = instance.avatar_professional
            
        elif scope == 'legal' and instance.avatar_legal:
            selected_avatar = instance.avatar_legal


        # check if the person asking is the Owner OR an admin
        is_owner = (user == instance.user) or (user and user.is_staff)

        raw_atomic_names = names if is_owner else None

        # Define Base Names
        if prefs.get('name_order') == 'family_first':
            latin_full_name = f"{names.get('family', '')} {names.get('given', '')}".strip()
        else:
            latin_full_name = f"{names.get('given', '')} {names.get('family', '')}".strip()

        # Localized Smart Name
        native_dict = names.get('native', {})
        smart_name = latin_full_name
        if isinstance(native_dict, dict) and requested_lang in native_dict:
            smart_name = native_dict[requested_lang]

        # Context Logic
        display_name = "Restricted User"
        native_display = None
        email_display = "******"
        
        # LEGAL
        # PURPOSE: Verification, Government, Contracts
        # BEHAVIOR: Shows EVERYTHING (Native script, Full Legal Name, Real Email)
        if scope == 'legal':
            display_name = latin_full_name 
            native_display = native_dict.get(requested_lang) if isinstance(native_dict, dict) else None
            email_display = user.email 

        # PROFESSIONAL
        # PURPOSE: Business, Resume, LinkedIn
        # BEHAVIOR: Polished & International. Hides Native Script. Prefers Alias or Latin.
        elif scope == 'professional':
            # If no alias, fallback to Latin Full Name (Standard Business English)
            display_name = names.get('professional_alias') or latin_full_name
            native_display = None # Clean look, no characters
            email_display = user.email 

        # SOCIAL
        # PURPOSE: Chat apps, Forums, Casual
        # BEHAVIOR: Casual. Hides Family Name if possible. Masks Email.
        elif scope == 'social':
            # Priority: Nickname -> Given Name (Casual) -> Smart Name (Fallback)
            # Difference: Uses "Jun Hao" instead of "Lim Jun Hao"
            display_name = names.get('nickname') or names.get('given') or smart_name
            native_display = None
            
            # Mask Email
            if user.email:
                try:
                    name_part, domain = user.email.split('@')
                    email_display = f"{name_part[0]}****@{domain}"
                except:
                    email_display = "******"

        # RELIGIOUS
        # PURPOSE: Church/Temple
        # BEHAVIOR: Specific Religious Identity.
        elif scope == 'religious':
            rel_name = names.get('religious_name')
            # Priority: Religious Name + Family -> Smart Name
            display_name = f"{rel_name} {names.get('family', '')}" if rel_name else smart_name
            native_display = None
            email_display = "******"

        # Return Final JSON
        return {
            "id": str(instance.id),
            "username": user.username,
            "email": email_display,
            "context_type": scope,
            "atomic_names": raw_atomic_names,
            "identity": {
                "full_name": display_name,
                "native_name": native_display, # Only visible in Legal
                "honorifics": names.get('honorifics', '')
            },
            "preferences": prefs, # Always return the object
            "avatar": selected_avatar.url if selected_avatar else None,
            "created_at": instance.created_at
        }