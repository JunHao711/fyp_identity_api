from django.urls import path
from .views import ProfileView

urlpatterns = [
    # The "Context" magic happens in the Headers, not the URL
    path('me/', ProfileView.as_view(), name='profile-detail')
]