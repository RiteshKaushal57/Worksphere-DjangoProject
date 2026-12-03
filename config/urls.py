from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from rest_framework_simplejwt.views import TokenBlacklistView


urlpatterns = [
    path('admin/', admin.site.urls),
    path("api-auth/", include("rest_framework.urls")),
    path('api/organizations/', include('apps.organizations.urls')),
    path("api/accounts/", include("apps.accounts.urls")),
    path(
    "api/accounts/token/",
    TokenObtainPairView.as_view(),
    name="token-obtain-pair"),
    path("api/organizations/", include("apps.teams.urls")),

path(
    "api/accounts/token/refresh/",
    TokenRefreshView.as_view(),
    name="token-refresh"
),
path(
    "api/accounts/token/blacklist/",
    TokenBlacklistView.as_view(),
    name="token-blacklist"
),


]
