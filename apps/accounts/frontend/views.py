from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView

from .forms import LoginForm, RegistrationForm


class UserRegistrationView(SuccessMessageMixin, CreateView):

    form_class = RegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("account-login")

    success_message = "Your account has been created successfully. Please log in."


class UserLoginView(LoginView):

    form_class = LoginForm
    template_name = "accounts/login.html"

    redirect_authenticated_user = True


class UserLogoutView(LogoutView):

    next_page = reverse_lazy("account-login")


class DashboardView(LoginRequiredMixin, TemplateView):

    template_name = "accounts/dashboard.html"