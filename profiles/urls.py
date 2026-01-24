from django.urls import path
from .views import ProfileView, ProfileDetailView, AccessHistoryView

urlpatterns = [
    # The "Context" magic happens in the Headers, not the URL
    path('me/', ProfileView.as_view(), name='my-profile'),
    # route to look up others by ID
    path('<uuid:id>/', ProfileDetailView.as_view(), name='profile-detail'),
    # history of who access my profile
    path('me/history/', AccessHistoryView.as_view(), name='access-history')
]