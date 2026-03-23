from rest_framework import serializers
from .models import (
    Profile, 
    ExternalLink, 
    AuditLog, 
    IdentitySnapshot, 
    UserAvatar,
    UserConsent
)
from django.contrib.auth.models import User
from django.db import models, transaction
from .strategies import ContextStrategyFactory
from drf_spectacular.utils import extend_schema_field
from drf_spectacular.types import OpenApiTypes
from django.utils import timezone
from allauth.account.models import EmailAddress

# Audit log 
class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.ReadOnlyField(source='actor.username')
    
    class Meta:
        model = AuditLog
        fields = ['id', 'actor_username', 'context_accessed', 'status', 'reason', 'timestamp', 'trace_id', 'ip_address', 'path']

# External link
class ExternalLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalLink
        fields = ['provider', 'url', 'label', 'context_type']

# Register
class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'password', 'email']

    def create(self, validated_data):
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=validated_data['username'],
                    password=validated_data['password'],
                    email=validated_data['email']
                )

                # Once account created, profile will auto create in signals.py

                EmailAddress.objects.create(
                    user=user, 
                    email=user.email, 
                    primary=True, 
                    verified=True
                )

                return user
        except Exception as e:
            raise e

# Core profile
class ProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()
    links = serializers.SerializerMethodField()
    gender_info = serializers.SerializerMethodField()
    change_reason = serializers.CharField(write_only=True, required=False)

    avatar = serializers.ImageField(write_only=True, required=False) 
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
            'gender_identity',
            'show_gender_publicly',
            'pronouns',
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
            'id', 'user_id', 'updated_at', 'is_onboarded'
        ]

    def validate_atomic_names(self, value):
        '''
        Ensures JSON payload is an object and contains required keys.
        '''
        if not isinstance(value, dict):
            raise serializers.ValidationError("atomic_names must be a JSON object.")

        required_keys = ['given', 'family']
        missing_keys = [key for key in required_keys if key not in value]

        if missing_keys:
            raise serializers.ValidationError(f"Missing required name field: {', '.join(missing_keys)}")

        return value

    def validate(self, attrs):
        """
        If the profile is legally verified, block attempts to tamper with core legal fields.
        """
        # only update and user passed KYC
        if self.instance and self.instance.is_legal_verified:
            # block for temper atomic_names
            if 'atomic_names' in attrs:
                new_names = attrs['atomic_names']
                old_names = self.instance.atomic_names
                if new_names.get('given') != old_names.get('given') or new_names.get('family') != old_names.get('family'):
                    raise serializers.ValidationError({
                        "atomic_names": "Your legal names are verified and locked. Contact support to change them."
                    })
            
            # block for temper nric
            identity_data = self.initial_data.get('identity', {})
            if 'nric' in identity_data and identity_data['nric'] != self.instance.nric:
                raise serializers.ValidationError({
                    "identity": "Your NRIC is verified and locked. Tampering is logged."
                })
                
        return attrs
    
    def update(self, instance, validated_data):
        reason = validated_data.pop('change_reason', 'User self-update')
        instance._change_reason = reason

        email = self.initial_data.get('email')
        if email and instance.user.email != email:
            if User.objects.filter(email=email).exclude(id=instance.user.id).exists():
                raise serializers.ValidationError({"email": "Email already in use."})
            instance.user.email = email
            instance.user.save()

        if 'email' in self.initial_data:
            new_email = self.initial_data.get('email')
            if new_email and instance.user.email != new_email:
                if User.objects.filter(email=new_email).exists():
                    raise serializers.ValidationError({"email": "This email is already in use by another account."})
                instance.user.email = new_email
                instance.user.save()

        # Update NRIC only if passed the validate() lock check
        if 'identity' in self.initial_data:
            identity_data = self.initial_data.get('identity', {})
            if 'nric' in identity_data:
                instance.nric = identity_data['nric']

        # Handling Links
        if 'links' in self.initial_data:
            links_data = self.initial_data.get('links')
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

        # Handling Multiple Avatars
        request = self.context.get('request')
        if request and request.FILES:
            for context_code in ['public', 'social', 'professional', 'religious', 'legal']:
                file_key = 'avatar' if context_code == 'public' else f'avatar_{context_code}'
                if file_key in request.FILES:
                    image_file = request.FILES[file_key]
                    UserAvatar.objects.update_or_create(
                        profile=instance,
                        context_type=context_code,
                        defaults={'image': image_file}
                    )
                  
        updated_instance = super().update(instance, validated_data)

        request = self.context.get('request')
        if request and request.user.is_authenticated:
            trace_id = getattr(request, 'trace_id', 'no-trace-id')
            client_ip = getattr(request, 'client_ip', request.META.get('REMOTE_ADDR', '0.0.0.0'))
            
            # used to log what info    user changed
            action_desc = "User updated profile."
            if 'identity' in self.initial_data and 'nric' in self.initial_data['identity']:
                action_desc = "User updated core identity/NRIC."
            elif not instance.is_onboarded and updated_instance.is_onboarded:
                action_desc = "User completed initial onboarding."

            AuditLog.objects.create(
                actor=request.user,
                target_profile=updated_instance,
                trace_id=trace_id,
                path=request.path,
                context_accessed=getattr(request, 'context_scope', 'self-update'),
                reason=action_desc,
                status='SUCCESS',
                ip_address=client_ip
            )

        return updated_instance
        
    @extend_schema_field(ExternalLinkSerializer(many=True))
    def get_links(self, instance):

        if isinstance(instance,User):
            if not hasattr(instance, 'profile'):
                return []
            instance = instance.profile

        request = self.context.get('request')
        scope = getattr(request, 'context_scope', 'public')
        links = instance.links.filter(
            models.Q(context_type=scope) | models.Q(context_type='public')
        )
        return ExternalLinkSerializer(links, many=True).data
    
    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_gender_info(self, instance):

        if isinstance(instance, User):
            if not hasattr(instance, 'profile'):
                return {"identity": "", "show_gender_publicly": False}
            instance = instance.profile
        
        return {
            "identity": instance.gender_identity,
            "show_gender_publicly": instance.show_gender_publicly
        }

    @extend_schema_field(OpenApiTypes.URI)
    def get_avatar_url(self, instance):

        if isinstance(instance, User):
            if not hasattr(instance, 'profile'):
                return None
            instance = instance.profile

        request = self.context.get('request')
        scope = getattr(request, 'context_scope', 'public') 

        avatar_obj = instance.avatars.filter(context_type=scope).first()
        if not avatar_obj:
            avatar_obj = instance.avatars.filter(context_type='public').first()
        
        if avatar_obj and avatar_obj.image:
            return request.build_absolute_uri(avatar_obj.image.url)
        
        if scope == 'social':
            return instance.preferences.get('social_avatar_url')
        
        return None
    
    def to_representation(self, instance):
        base_data = super().to_representation(instance)
        
        request = self.context.get('request')
        scope = getattr(request, 'context_scope', 'public')        
        
        StrategyClass = ContextStrategyFactory.get_strategy(scope)
        strategy_executor = StrategyClass(instance, request, base_data)
        
        return strategy_executor.execute()

# Identity snapshot
class IdentitySnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = IdentitySnapshot
        fields = ['id', 'snapshot_data', 'change_reason', 'created_at']
        read_only_fields = ['id', 'snapshot_data', 'change_reason', 'created_at']

# Change password
class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True)

# User login
class UserLoginSerializer(serializers.ModelSerializer):
    """
    Used for dj-rest-auth login and return profile serializer
    """
    profile_details = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'profile_details']

    def get_profile_details(self, obj):
        profile = getattr(obj, 'profile', None)
        if profile:
            return ProfileSerializer(profile, context=self.context).data
        return None
    
# User consent management
class UserConsentSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserConsent
        fields = ['id', 'app_name', 'client_id', 'scope', 'created_at']
        read_only_fields = ['id', 'created_at']