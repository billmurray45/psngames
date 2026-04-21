from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth import views as auth_views

from .forms import LoginForm, RegistrationForm
from .models import EmailVerificationToken
from .security import (
    get_client_ip,
    is_login_blocked,
    is_register_blocked,
    is_resend_blocked,
    record_attempt,
    clear_failed_attempts,
    send_verification_email,
    LoginAttemptEventType,
)


@require_POST
def login_view(request):
    if request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Вы уже авторизованы.'}, status=403)

    ip = get_client_ip(request)

    if is_login_blocked(ip):
        return JsonResponse({
            'success': False,
            'blocked': True,
            'error': 'Слишком много неудачных попыток. Попробуйте через 15 минут.',
        }, status=429)

    form = LoginForm(request.POST)
    if form.is_valid():
        user = form.get_user()
        clear_failed_attempts(ip)
        login(request, user)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        record_attempt(
            ip,
            event_type=LoginAttemptEventType.LOGIN,
            email=user.email,
            success=True,
            user=user,
            user_agent=user_agent,
        )
        if not request.POST.get('remember_me'):
            request.session.set_expiry(0)
        else:
            request.session.set_expiry(2592000)  # 30 дней
        return JsonResponse({'success': True})

    record_attempt(
        ip,
        event_type=LoginAttemptEventType.LOGIN,
        email=form.data.get('email', '')[:254],
        success=False,
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
    )
    return JsonResponse({'success': False, 'errors': form.errors}, status=400)


@require_POST
def register_view(request):
    if request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Вы уже авторизованы.'}, status=403)

    ip = get_client_ip(request)

    if is_register_blocked(ip):
        return JsonResponse({
            'success': False,
            'blocked': True,
            'error': 'Слишком много регистраций с вашего IP. Попробуйте через час.',
        }, status=429)

    form = RegistrationForm(request.POST)
    if form.is_valid():
        user = form.save()  # is_active=True, is_verified=False
        record_attempt(
            ip,
            event_type=LoginAttemptEventType.REGISTER,
            email=user.email,
            success=True,
        )
        send_verification_email(user, request)
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        request.session['verification_email'] = user.email
        return JsonResponse({
            'success': True,
            'verify': True,
            'redirect': '/auth/verify-email/sent/',
        })

    return JsonResponse({'success': False, 'errors': form.errors}, status=400)


@require_POST
@login_required
def logout_view(request):
    logout(request)
    return redirect('index')


@require_GET
def verify_email_view(request, token):
    from django.db import transaction
    with transaction.atomic():
        try:
            token_obj = (
                EmailVerificationToken.objects
                .select_for_update()
                .select_related('user')
                .get(token=token)
            )
        except EmailVerificationToken.DoesNotExist:
            return redirect(reverse('users:verify_email_invalid'))

        if token_obj.is_expired():
            token_obj.delete()
            return redirect(reverse('users:verify_email_expired'))

        user = token_obj.user
        user.is_verified = True
        user.save(update_fields=['is_verified'])
        token_obj.delete()

    if not request.user.is_authenticated:
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')

    request.session['email_just_verified'] = True
    return redirect(reverse('users:verify_email_success'))


def email_verification_sent_view(request):
    if not request.user.is_authenticated or getattr(request.user, 'is_verified', True):
        return redirect('index')
    email = request.session.pop('verification_email', None) or request.user.email
    return render(request, 'registration/email_verification_sent.html', {'email': email})


def email_verified_view(request):
    if not request.user.is_authenticated or not request.session.pop('email_just_verified', False):
        return redirect('index')
    return render(request, 'registration/email_verified.html')


def email_verification_invalid_view(request):
    return render(request, 'registration/email_verification_invalid.html')


def email_verification_expired_view(request):
    return render(request, 'registration/email_verification_expired.html')


@require_POST
def resend_verification_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Требуется авторизация.'}, status=401)
    if getattr(request.user, 'is_verified', True):
        return JsonResponse({'success': False, 'error': 'Email уже подтверждён.'}, status=403)

    from django.utils import timezone
    from datetime import timedelta

    ip = get_client_ip(request)

    if is_resend_blocked(ip):
        return JsonResponse({
            'success': False,
            'error': 'Слишком много запросов. Попробуйте через час.',
        }, status=429)

    try:
        last_token = EmailVerificationToken.objects.get(user=request.user)
        if timezone.now() - last_token.created_at < timedelta(minutes=1):
            return JsonResponse({'success': False, 'error': 'Подождите минуту перед повторной отправкой.'}, status=429)
    except EmailVerificationToken.DoesNotExist:
        pass

    record_attempt(
        ip,
        event_type=LoginAttemptEventType.RESEND,
        email=request.user.email,
        success=True,
        user=request.user,
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
    )
    send_verification_email(request.user, request)
    return JsonResponse({'success': True})


# Password Reset

class GuestOnlyMixin:
    """Редирект на главную если пользователь уже авторизован."""
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('index')
        return super().dispatch(request, *args, **kwargs)


class PasswordResetView(GuestOnlyMixin, auth_views.PasswordResetView):
    def form_valid(self, form):
        self.request.session['password_reset_submitted'] = True
        return super().form_valid(form)


class PasswordResetDoneView(GuestOnlyMixin, auth_views.PasswordResetDoneView):
    def dispatch(self, request, *args, **kwargs):
        if not request.session.pop('password_reset_submitted', False):
            return redirect('users:password_reset')
        return super().dispatch(request, *args, **kwargs)


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    def form_valid(self, form):
        user = form.save()
        if not user.is_verified:
            user.is_verified = True
            user.save(update_fields=['is_verified'])
        self.request.session['password_reset_complete'] = True
        return super().form_valid(form)


class PasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    def dispatch(self, request, *args, **kwargs):
        if not request.session.pop('password_reset_complete', False):
            return redirect('users:password_reset')
        return super().dispatch(request, *args, **kwargs)


@login_required
def login_history_view(request):
    history = request.user.login_history.select_related('user').order_by('-created_at')[:20]
    return render(request, 'registration/login_history.html', {'history': history})
