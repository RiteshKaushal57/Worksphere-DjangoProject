from django.contrib import admin
from django.urls import path, include

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenBlacklistView,
)

from apps.tasks.views import MyTasksView


urlpatterns = [

    # Browser frontend
    path("", include("apps.accounts.frontend.urls")),
    path(
    "organizations/",
    include("apps.organizations.frontend.urls")
),

    # Django Admin
    path("admin/", admin.site.urls),

    # DRF Browsable API Authentication
    path("api-auth/", include("rest_framework.urls")),

    # Organizations
    path(
        "api/organizations/",
        include("apps.organizations.urls")
    ),

    # Accounts API
    path(
        "api/accounts/",
        include("apps.accounts.urls")
    ),

    # JWT Authentication
    path(
        "api/accounts/token/",
        TokenObtainPairView.as_view(),
        name="token-obtain-pair"
    ),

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

    # Teams API
    path(
        "api/organizations/",
        include("apps.teams.urls")
    ),

    # Projects API
    path(
        "api/organizations/",
        include("apps.projects.urls")
    ),

    # Tasks API
    path(
        "api/organizations/",
        include("apps.tasks.urls")
    ),

    # My Tasks API
    path(
        "api/tasks/my/",
        MyTasksView.as_view(),
        name="my-tasks"
    ),

    # Collaboration API
    path(
        "api/",
        include("apps.collaboration.urls")
    ),

]