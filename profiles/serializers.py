from rest_framework import serializers
from .models import Profile, ExternalLink, AuditLog, IdentitySnapshot
from django.contrib.auth.models import User
from django.db import models
from django.db import transaction
from .strategies import ContextStrategyFactory
from django.core.cache import cache
from drf_spectacular.utils import extend_schema_field
from drf_spectacular.types import OpenApiTypes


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

        request = self.context.get('request')
        if request and request.FILES:
            for context_code in ['public', 'social', 'professional', 'religious', 'legal']:
                file_key = 'avatar' if context_code == 'public' else f'avatar_{context_code}'
                
                # Check if this specific context's file is in the request
                if file_key in request.FILES:
                    image_file = request.FILES[file_key]
                    # Update or create the avatar ONLY for this specific context
                    from .models import UserAvatar # Ensure import
                    UserAvatar.objects.update_or_create(
                        profile=instance,
                        context_type=context_code,
                        defaults={'image': image_file}
                    )
            
        instance = super().update(instance, validated_data)

        contexts_to_clear = ['public', 'legal', 'social', 'professional', 'religious']
        keys_to_delete = [f"profile_data_{instance.id}_context_{c}" for c in contexts_to_clear]
        cache.delete_many(keys_to_delete)

        try:
            cache.delete_pattern(f"profile_data_{instance.id}_*")
        except AttributeError:
            contexts_to_clear = [
                'public', 
                'legal', 
                'social', 
                'professional', 
                'religious'
            ]
            langs_to_clear = ['en', 'zh', 'ja', 'es', 'ar']
            keys_to_delete = [
                f"profile_data_{instance.id}_context_{ctx}_lang_{lang}" 
                for ctx in contexts_to_clear 
                for lang in langs_to_clear
            ]
            cache.delete_many(keys_to_delete)
        
        return instance
        
    @extend_schema_field(ExternalLinkSerializer(many=True))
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
    
    @extend_schema_field(OpenApiTypes.OBJECT)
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

    @extend_schema_field(OpenApiTypes.URI)
    def get_avatar_url(self,instance):
        '''
        Returns the specific image for the current context
        falling back to the default avatar if a specific one doesn't exist.
        '''
        request = self.context.get('request')
        scope = getattr(request, 'context_scope', None) or request.headers.get('X-Context-Identity', 'public') # get current context

        # try to matching context
        avatar_obj = instance.avatars.filter(context_type=scope).first()
        
        # if not found, go to default
        if not avatar_obj:
            avatar_obj = instance.avatars.filter(context_type='public').first()
        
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
        Core of context-aware identity using the Strategy Pattern.
        Dynamically delegates the JSON reconstruction to the correct strategy.
        '''
        # let DRF process the standard fields (avatar_url, links, gender_info)
        base_data = super().to_representation(instance)
        
        # extract context scope
        request = self.context.get('request')
        scope = getattr(request, 'context_scope', None) or request.headers.get('X-Context-Identity', 'public')        
        # dynamic strategy selection
        StrategyClass = ContextStrategyFactory.get_strategy(scope)
        strategy_executor = StrategyClass(instance, request, base_data)
        
        return strategy_executor.execute()
    
# 
class IdentitySnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = IdentitySnapshot
        fields = ['id', 'snapshot_data', 'change_reason', 'created_at']
        read_only_fields = ['id', 'snapshot_data', 'change_reason', 'created_at']

class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True)
