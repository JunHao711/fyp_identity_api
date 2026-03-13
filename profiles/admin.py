from django.contrib import admin
from .models import Profile, AuditLog, UserAvatar, ExternalLink, IdentitySnapshot, ContextRule
from django.utils.html import mark_safe
# username: admin
# password: admin12345

# hacker
# iwanthackit123

# globaluser
# password123

# Register your models here.
class UserAvatarIniline(admin.TabularInline):
    model = UserAvatar
    extra = 0
    # fields = ['context_type','image']
    readonly_fields = ['preview_image']

    def preview_image(self,obj):
        if obj.image:
            return mark_safe(f'<img src="{obj.image.url}" style="height: 50px;"/>')
        return ''

class ExternalLink(admin.TabularInline):
    model = ExternalLink
    extra = 1

class IdentitySnapshot(admin.TabularInline):
    model = IdentitySnapshot
    extra = 0
    readonly_fields = ['snapshot_data', 'created_at', 'change_reason']
    can_delete = False # cannot delete history 

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user','id','created_at','is_onboarded']
    inlines = [UserAvatarIniline,ExternalLink,IdentitySnapshot]

    fieldsets = (
        (None, {'fields': ('user', 'is_onboarded','atomic_names', 'preferences')}),
        ('Gender Identity', {'fields': ('gender_identity', 'show_gender_publicly')}),
    )

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['id','actor','target_profile','context_accessed','status','timestamp']
    readonly_fields = ['timestamp']

@admin.register(ContextRule)
class ContextRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'requires_authentication', 'requires_admin_network')
    list_filter = ('is_active', 'requires_authentication')
    search_fields = ('name',)
    ordering = ('name',)