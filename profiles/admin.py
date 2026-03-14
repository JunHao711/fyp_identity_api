from django.contrib import admin
from django.utils.html import mark_safe
from .models import (
    Profile, 
    AuditLog, 
    UserAvatar, 
    ExternalLink, 
    IdentitySnapshot, 
    ContextRule
)
# username: admin
# password: admin12345

# hacker
# iwanthackit123

# globaluser
# password123

# iniline avatar management
class UserAvatarInline(admin.TabularInline):
    model = UserAvatar
    extra = 0
    readonly_fields = ['preview_image']

    def preview_image(self,obj):
        if obj.image:
            return mark_safe(f'<img src="{obj.image.url}" style="height: 50px; border-radius: 5px;"/>')
        return 'No Image'

class ExternalLinkInline(admin.TabularInline):
    model = ExternalLink
    extra = 1

class IdentitySnapshotInline(admin.TabularInline):
    model = IdentitySnapshot
    extra = 0
    readonly_fields = ['snapshot_data', 'created_at', 'change_reason']
    can_delete = False # cannot delete history 

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'is_legal_verified', 'is_onboarded', 'created_at']
    list_filter = ['is_legal_verified', 'is_onboarded', 'created_at']
    search_fields = ['user__username', 'nric', 'id']

    inlines = [UserAvatarInline, ExternalLinkInline, IdentitySnapshotInline]

    def masked_nric(self,obj):
        if not obj or not obj.nric:
            return "Not Provided"
        # just keep last 2 digit
        if len(obj.nric) <= 2:
            return "*******"
        return f"{'*' * (len(obj.nric) - 4)}{obj.nric[-4:]}"
    
    masked_nric.short_description = "National ID (NRIC)"

    def get_readonly_fields(self, request, obj=None):
        readonly = super().get_readonly_fields(request, obj)
        # if not super user, masked_nric readonly
        if not request.user.is_superuser:
            return list(readonly) + ['masked_nric']
        return readonly

    def get_fieldsets(self, request, obj=None):
        base_fieldsets = [
            ('Account Status', {
                'fields': ('user', 'is_onboarded', 'is_legal_verified')
            }),
            ('Core Identity Data (JSONB)', {
                'fields': ('atomic_names', 'preferences'),
                'description': "Manage multiple names (given, family, nickname, professional_alias, religious_name, etc.)"
            }),
            ('Diversity & Sensitivity', {
                'fields': ('gender_identity', 'pronouns', 'show_gender_publicly'),
                'classes': ('collapse',),
            }),
        ]
        
        if request.user.is_superuser:
            base_fieldsets.insert(2, (
                'Legal Information (RESTRICTED ACCESS)', {
                    'fields': ('nric',),
                    'description': "SUPERUSER ONLY: Raw NRIC data is exposed."
                }
            ))
        else:
            base_fieldsets.insert(2, (
                'Legal Information (MASKED)', {
                    'fields': ('masked_nric',),
                    'description': "NRIC is masked for standard staff."
                }
            ))
            
        return base_fieldsets

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'actor', 'status', 'target_profile', 'context_accessed']
    list_filter = ['context_accessed', 'status', 'timestamp']
    readonly_fields = ['id', 'actor', 'target_profile', 'context_accessed', 'status', 'timestamp']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None): 
        return False

@admin.register(ContextRule)
class ContextRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'description')
    list_editable = ('is_active',)
    search_fields = ('name',)
    ordering = ('name',)
    fields = ('name', 'is_active', 'description')