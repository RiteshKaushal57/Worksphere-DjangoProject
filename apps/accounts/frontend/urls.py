from django.urls import path

from .views import (
    UserRegistrationView,
    UserLoginView,
    UserLogoutView,
    DashboardView,
)


urlpatterns = [

    path(
        "",
        DashboardView.as_view(),
        name="dashboard",
    ),

    path(
        "accounts/register/",
        UserRegistrationView.as_view(),
        name="account-register",
    ),

    path(
        "accounts/login/",
        UserLoginView.as_view(),
        name="account-login",
    ),

    path(
        "accounts/logout/",
        UserLogoutView.as_view(),
        name="account-logout",
    ),

]