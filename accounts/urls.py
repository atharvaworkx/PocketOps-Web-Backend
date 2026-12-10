from django.urls import path

from .views import ChangePasswordView, CsrfTokenView, LoginView, LogoutView, MeView, RegisterView

urlpatterns = [
    path("csrf/", CsrfTokenView.as_view(), name="api-csrf"),
    path("register/", RegisterView.as_view(), name="api-register"),
    path("login/", LoginView.as_view(), name="api-login"),
    path("logout/", LogoutView.as_view(), name="api-logout"),
    path("me/", MeView.as_view(), name="api-me"),
    path("change-password/", ChangePasswordView.as_view(), name="api-change-password"),
]
