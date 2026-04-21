from django.shortcuts import redirect
from django.urls import reverse_lazy

# URL'ы, доступные неверифицированным пользователям.
# Используем строки-префиксы для startswith(), а не reverse() —
# здесь нужны именно префиксы, а не точные URL.
ALLOWED_PATH_PREFIXES = (
    '/auth/verify-email/',  # покрывает /sent/, /resend/, /success/, /expired/, /invalid/ и сам токен
    '/auth/logout/',
    '/static/',
    '/media/',
)

# reverse_lazy — безопасен в теле модуля (вычисляется при первом обращении,
# не при импорте, когда URL resolver ещё не инициализирован)
_VERIFY_EMAIL_SENT_URL = reverse_lazy('users:verify_email_sent')


class EmailVerificationMiddleware:
    """
    Авторизованный, но неверифицированный пользователь видит только
    страницу с просьбой подтвердить email.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            request.user.is_authenticated
            and not getattr(request.user, 'is_verified', True)
            and not any(request.path.startswith(p) for p in ALLOWED_PATH_PREFIXES)
        ):
            return redirect(_VERIFY_EMAIL_SENT_URL)

        return self.get_response(request)
