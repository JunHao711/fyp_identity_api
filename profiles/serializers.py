from rest_framework import serializers
from .models import Profile, ExternalLink, AuditLog
from django.contrib.auth.models import User
from django.db import models
from django.db import transaction

# Audit log 
class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.ReadOnlyField(source='actor.username')
    
    class Meta:
        model = AuditLog
        fields = ['id', 'actor_username', 'context_accessed', 'status', 'timestamp']

# External link
class ExternalLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalLink
        fields = ['provider', 'url', 'label','context_type']

# register
class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'password','email']

    password = serializers.CharField(write_only=True) # true for prevent password return to frontend

    def create(self, validated_data):
        try:
            with transaction.atomic():
                # Create the Auth User
                user = User.objects.create_user(
                    username=validated_data['username'],
                    password=validated_data['password'],
                    email=validated_data['email']
                )
        
                # Create the Profile automatically
                # We start with empty JSON. The user will PUT data later.
                Profile.objects.create(user=user, atomic_names={})
        
                return user
        except Exception as e:
            raise e

# Core profile
class ProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()
    links = serializers.SerializerMethodField()
    gender_info = serializers.SerializerMethodField()
    change_reason = serializers.CharField(write_only=True, required=False)

    avatar = serializers.ImageField(write_only=True, required=False) # for default/public
    avatar_social = serializers.ImageField(write_only=True, required=False)
    avatar_professional = serializers.ImageField(write_only=True, required=False)
    avatar_religious = serializers.ImageField(write_only=True, required=False)
    avatar_legal = serializers.ImageField(write_only=True, required=False)
    
    class Meta:
        model = Profile
        fields = [
            'id', 
            'user_id', 
            'atomic_names', 
            'preferences',
            'links', 
            'nric',
            'gender_info',
            'avatar_url',
            'updated_at',
            'change_reason',
            'is_onboarded',
            'avatar', 
            'avatar_social', 
            'avatar_professional', 
            'avatar_legal',
            'avatar_religious'
        ]
        read_only_fields = [
            'id','user_id','updated_at','is_onboarded'
        ]
    
    def update(self,instance,validated_data):
        '''
        Custom update logic to handle related models:
        1. Updates linked User email.
        2. Replaces all external links (Delete-and-Create strategy).
        3. Triggers audit logs via 'change_reason'.
        4. Manages multiple context-based avatars.
        '''
        # extract change_reason
        reason = validated_data.pop('change_reason', None)

        avatars_upload = {
            'public': validated_data.pop('avatar', None),      # front-end sends 'avatar' for default
            'social': validated_data.pop('avatar_social', None),
            'professional': validated_data.pop('avatar_professional', None),
            'religious': validated_data.pop('avatar_religious', None),
            'legal': validated_data.pop('avatar_legal', None)
        }

        if 'email' in self.initial_data:
            new_email = self.initial_data.get('email')
            # Only update when the email is not empty and has changed.
            if new_email and instance.user.email != new_email:
                # check new email was exist in other user email
                if User.objects.filter(email=new_email).exists():
                    raise serializers.ValidationError({"email": "This email is already in use by another account."})
                
                instance.user.email = new_email
                instance.user.save()

        if 'identity' in self.initial_data:
            identity_data = self.initial_data.get('identity', {})
            # Only update when the nric exists 
            if 'nric' in identity_data:
                instance.nric = identity_data['nric']

        if 'links' in self.initial_data:
            links_data = self.initial_data.get('links')
            
            # clear all and rebuild
            instance.links.all().delete()
            
            for link in links_data:
                if link.get('url'):
                    ExternalLink.objects.create(
                        profile=instance,
                        provider=link.get('provider', 'website'),
                        url=link.get('url'),
                        label=link.get('label', ''),
                        context_type=link.get('context_type', 'public')
                    )
    
        if reason:
            instance._change_reason = reason

        if not instance.is_onboarded:
            instance.is_onboarded = True
            
        instance = super().update(instance, validated_data)

        for context, image_file in avatars_upload.items():
            if image_file:
                instance.avatars.update_or_create(
                    context_type=context,
                    defaults={'image': image_file}
                )
        
        return instance
        
    def get_links(self, instance):
        '''
        return the specific external link based on scope
        '''
        request = self.context.get('request')
        scope = getattr(request, 'context_scope', 'public')
        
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
        Returns the specific image for the current context
        falling back to the default avatar if a specific one doesn't exist.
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
        '''
        Core of context-aware identity
        reshapes output JSON based on the scope
        '''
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
        display_name = latin_full_name
        native_display = None
        email_display = None
        nric_display = None

        if scope == 'public':
             # 如果用户设置了“隐身模式”（可选功能），才显示 Restricted
             if not prefs.get('is_public_searchable', True):
                 display_name = "Restricted User"
        
        # LEGAL
        # PURPOSE: Verification, Government, Contracts
        # BEHAVIOR: Shows EVERYTHING (Native script, Full Legal Name, Real Email)

        if scope == 'legal':
            display_name = latin_full_name 
            native_display = native_dict.get(requested_lang) if isinstance(native_dict, dict) else None
            email_display = user.email 
            nric_display = instance.nric

        # PROFESSIONAL
        # PURPOSE: Business, Resume, LinkedIn
        # BEHAVIOR: Polished & International. Hides Native Script. Prefers Alias or Latin.
        elif scope == 'professional':
            # If no alias, fallback to Latin Full Name (Standard Business English)
            display_name = names.get('professional_alias') or latin_full_name
            native_display = None # Clean look, no characters
            show_email = prefs.get('show_email_professional', True)
            if show_email:
                email_display = user.email
            else:
                if user.email and '@' in user.email:
                    name_part, domain = user.email.split('@',1)
                    email_display = f"{name_part[0]}****@{domain}"
                else:
                    email_display="******"
        # SOCIAL
        # PURPOSE: Chat apps, Forums, Casual
        # BEHAVIOR: Casual. Hides Family Name if possible. Masks Email.
        elif scope == 'social':
            # Priority: Nickname -> Given Name (Casual) -> Smart Name (Fallback)
            # Difference: Uses "Jun Hao" instead of "Lim Jun Hao"
            display_name = names.get('nickname') or latin_full_name
            native_display = None
            prefs = {}
            
            # Mask Email
            if user.email and '@' in user.email:
                try:
                    name_part, domain = user.email.split('@', 1)
                    email_display = f"{name_part[0]}****@{domain}"
                except:
                    email_display = "******"
            else:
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
            "is_onboarded": instance.is_onboarded,
            "atomic_names": raw_atomic_names,
            "identity": {
                "full_name": display_name,
                "native_name": native_display, # Only visible in Legal
                "honorifics": names.get('honorifics', ''),
                "nric": nric_display
            },
            "gender_info": gender_data,  
            "links": links_data,       
            "preferences": prefs, # Always return the object
            "avatar": avatar_url,
            "created_at": instance.created_at
        }
    
