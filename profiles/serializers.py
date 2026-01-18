from rest_framework import serializers
from .models import Profile, ExternalLink, AuditLog
from django.contrib.auth.models import User
from django.db import models

# serializers.py 底部

class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.ReadOnlyField(source='actor.username')
    
    class Meta:
        model = AuditLog
        fields = ['id', 'actor_username', 'context_accessed', 'status', 'timestamp']

class ExternalLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalLink
        fields = ['provider', 'url', 'label']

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
    avatar_url = serializers.SerializerMethodField()
    links = serializers.SerializerMethodField()
    gender_info = serializers.SerializerMethodField()
    change_reason = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = Profile
        fields = [
            'id', 
            'user_id', 
            'atomic_names', 
            'preferences',
            'links', 
            'gender_info',
            'avatar_url',
            'updated_at',
            'change_reason'
        ]
        read_only_fields = [
            'id','user_id','updated_at'
        ]
    
    def update(self,instance,validated_data):
        # extract change_reason
        reason = validated_data.pop('change_reason', None)
    
        if reason:
            instance._change_reason = reason
            
        return super().update(instance, validated_data)
        
    def get_links(self, instance):
        request = self.context.get('request')
        scope = getattr(request, 'context_scope', 'public')
        
        # 逻辑：只显示符合当前 Context 的链接 + Public 的链接
        # 比如：Social Context 可以看到 Social 链接 + Public 链接
        links = instance.links.filter(
            models.Q(context_type=scope) | models.Q(context_type='public')
        )
        return ExternalLinkSerializer(links, many=True).data
    
    def get_gender_info(self, instance):
        request = self.context.get('request')
        scope = getattr(request, 'context_scope', 'public')
        user = getattr(request, 'user', None)
        is_owner = (user == instance.user)

        # 隐私逻辑
        # 1. 如果是 Owner，永远可见
        # 2. 如果是 Legal/Social，且用户允许公开，可见
        # 3. 如果是 Professional，可能用户想隐藏性别（防止职场歧视）- 这取决于你的业务逻辑
        
        # 这里写一个简单的逻辑：
        # 如果是 Owner 或者 scope不是 'public' (即 social/legal/prof)，显示
        # 可以在 preferences 里加一个开关来控制更细的粒度
        if is_owner or scope != 'public' or instance.show_gender_publicly:
            return {
                "identity": instance.gender_identity
            }
        return None # Public 且没开启公开时，隐藏

    def get_avatar_url(self,instance):
        '''
        get correct avatar from Useravatar

        '''
        request = self.context.get('request')
        scope = getattr(request,'context_scope','public') # get current context

        # try to matching context
        avatar_obj = instance.avatars.filter(context_type=scope).first()
        
        # if not found, go to default
        if not avatar_obj:
            avatar_obj = instance.avatars.filter(context_type='default').first()
        
        # if not found, return None
        if avatar_obj and avatar_obj.image:
            return request.build_absolute_uri(avatar_obj.image.url)
        
        return None
    
    def validate_atomic_names(self,value):
        '''
        Check that the JSON data has at least the minimum required fields
        dont want to save empty dict or random keys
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
        data = super().to_representation(instance) # get super data (include avatar_url )
        
        request = self.context.get('request') # get request
        user = getattr(request, 'user', None) # who from request
        # user = instance.user
        scope = getattr(request, 'context_scope', 'public') # what context from request
        
        # Get Inputs 
        requested_lang = getattr(request, 'context_lang', 'en')
        names = instance.atomic_names or {}
        prefs = instance.preferences or {}

        avatar_url = data.get('avatar_url')
        links_data = data.get('links')
        gender_data = data.get('gender_info')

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
            "gender_info": gender_data,  
            "links": links_data,       
            "preferences": prefs, # Always return the object
            "avatar": avatar_url,
            "created_at": instance.created_at
        }
    
