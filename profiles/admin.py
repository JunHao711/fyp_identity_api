from django.contrib import admin
from .models import Profile, AuditLog

# username: admin
# password: admin12345

# hacker
# iwanthackit123

# globaluser
# password123

# Register your models here.
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user','id','created_at']

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['id','actor','target_profile','context_accessed','status','timestamp']

