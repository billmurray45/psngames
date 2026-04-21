from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .views import (
    PasswordResetView, PasswordResetDoneView,
    PasswordResetConfirmView, PasswordResetCompleteView,
)

app_name = 'users'

urlpatterns = [
    path('auth/login/', views.login_view, name='login'),
    path('auth/register/', views.register_view, name='register'),
    path('auth/logout/', views.logout_view, name='logout'),
    path('auth/login-history/', views.login_history_view, name='login_history'),

    # Email verification
    path('auth/verify-email/<uuid:token>/', views.verify_email_view, name='verify_email'),
    path('auth/verify-email/resend/', views.resend_verification_view, name='resend_verification'),
    path('auth/verify-email/success/', views.email_verified_view, name='verify_email_success'),
    path('auth/verify-email/invalid/', views.email_verification_invalid_view, name='verify_email_invalid'),
    path('auth/verify-email/expired/', views.email_verification_expired_view, name='verify_email_expired'),
    path('auth/verify-email/sent/', views.email_verification_sent_view, name='verify_email_sent'),

    # Password reset flow (встроенный Django)
    path('auth/password-reset/',
         PasswordResetView.as_view(
             template_name='registration/password_reset_form.html',
             email_template_name='registration/password_reset_email.html',
             subject_template_name='registration/password_reset_subject.txt',
             success_url='/auth/password-reset/done/',
         ),
         name='password_reset'),

    path('auth/password-reset/done/',
         PasswordResetDoneView.as_view(
             template_name='registration/password_reset_done.html',
         ),
         name='password_reset_done'),

    path('auth/password-reset/<uidb64>/<token>/',
         PasswordResetConfirmView.as_view(
             template_name='registration/password_reset_confirm.html',
             success_url='/auth/password-reset/complete/',
         ),
         name='password_reset_confirm'),

    path('auth/password-reset/complete/',
         PasswordResetCompleteView.as_view(
             template_name='registration/password_reset_complete.html',
         ),
         name='password_reset_complete'),
]
