from rest_framework import serializers
from .models import Profile

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = [
            'id', 'user_id', 'atomic_names', 'preferences', 'avatar', 'updated_at'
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
        '''
        Intercepts the data before sending it to the user and change it 
        based on'X-Context-Identity' header
        
        :param self: Description
        :param instance: Description
        '''

        # get original data
        request = self.context.get('request')

        # default to public
        scope = getattr(request,'context_scope','public')
        lang = getattr(request, 'context_lang', 'en')
        names = instance.atomic_names or {}

        # Legal context
        if scope == 'legal':
            if lang == 'zh' and names.get('native_script'):
                primary_name = names.get('native_script')
                secondary_name = f"{names.get('family', '')} {names.get('given', '')}"
            else:
                primary_name = f"{names.get('family', '')} {names.get('given', '')}"
                secondary_name = names.get('native_script', '')

            return{
                "id": str(instance.id),
                "context": "legal",
                "data": {
                    # Combine fields for the Official Legal Name
                    "full_legal_name": primary_name.strip(),
                    "alternate_name": secondary_name.strip(), # Useful for UI subtitles
                    "legal_id_last4": names.get('legal_id_last4', '****'),
                    "honorifics": names.get('honorifics', '')
                }
            }
        
        # Social context
        elif scope == 'social':
            # Priority: Nickname -> Given Name -> "User"
            display_name = names.get('nickname') or names.get('given', 'User')
            
            return {
                "id": str(instance.id),
                "context": "social",
                "data": {
                    "display_name": display_name,
                    # We will add the avatar URL logic here later
                    "avatar_url": instance.avatar.url if instance.avatar else None
                }
            }
        
        # deny-by-default
        return {
            "id": str(instance.id),
            "context": "public",
            "info": "Restricted Access. Please provide a valid Context Header."
        }