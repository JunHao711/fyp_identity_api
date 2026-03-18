from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ( ProfileView,
                    RegisterView, 
                    ExportView, 
                    DeleteView, 
                    ProfileDetailView,
                    AccessHistoryView,
                    IdentitySnapshotListView,
                    ChangePasswordView,
                    HealthCheckView,
                    UserConsentViewSet,
                    DeveloperKeyView
)

router = DefaultRouter()
router.register(r'consents', UserConsentViewSet, basename='user-consent')

urlpatterns = [
    path('developer/key/', DeveloperKeyView.as_view(), name='developer-key'),
    path('', include(router.urls)),
    # The "Context" magic happens in the Headers, not the URL
    path('me/', ProfileView.as_view(), name='my-profile'),

    # history of who access my profile
    path('me/history/', AccessHistoryView.as_view(), name='access-history'),
    path('me/snapshots/', IdentitySnapshotListView.as_view(), name='identity-snapshots'), # <-- Add this line
    path('me/change-password/', ChangePasswordView.as_view(), name='change-password'), # <-- Add this
    
    # GDPR 
    path('export/', ExportView.as_view(), name='gdpr-export'),
    path('delete/', DeleteView.as_view(), name='gdpr-delete'),
    
    # Auth and system
    path('register/', RegisterView.as_view(), name='register'),
    path('health/', HealthCheckView.as_view(), name='health-check'),

    # route to look up others by ID
    path('<uuid:id>/', ProfileDetailView.as_view(), name='profile-detail'),
]