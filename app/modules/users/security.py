import uuid
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from ipware import get_client_ip as _ipware_get_client_ip


# Публичный алиас — импортируется в views.py, чтобы не тягать модели напрямую
# (откладываем import LoginAttempt до функций, чтобы избежать circular import при старте)
def _get_event_type_class():
    from .models import LoginAttempt
    return LoginAttempt.EventType


class _LazyEventType:
    """Прокси к LoginAttempt.EventType, доступный до полной инициализации приложений."""
    def __getattr__(self, name):
        return getattr(_get_event_type_class(), name)


LoginAttemptEventType = _LazyEventType()


# Лимиты
LOGIN_MAX_ATTEMPTS = 5        # попыток входа
LOGIN_WINDOW_MINUTES = 15     # за N минут
REGISTER_MAX_ATTEMPTS = 3     # регистраций
REGISTER_WINDOW_MINUTES = 60  # за N минут
RESEND_MAX_ATTEMPTS = 5       # повторных отправок верификации
RESEND_WINDOW_MINUTES = 60    # за N минут


def get_client_ip(request) -> str:
    """
    Возвращает реальный IP клиента.
    Использует django-ipware, который корректно обрабатывает цепочки
    прокси и не позволяет клиенту подделать IP через X-Forwarded-For.
    Если IP не удаётся определить — возвращает '0.0.0.0'.
    """
    ip, is_routable = _ipware_get_client_ip(request)
    if ip is None:
        return '0.0.0.0'
    return ip


def _is_rate_limited(ip: str) -> bool:
    """Возвращает True если rate limiting активен для данного IP."""
    return not getattr(settings, 'RATE_LIMIT_DISABLED', False)


def is_login_blocked(ip: str) -> bool:
    if not _is_rate_limited(ip):
        return False
    from .models import LoginAttempt
    since = timezone.now() - timedelta(minutes=LOGIN_WINDOW_MINUTES)
    count = LoginAttempt.objects.filter(
        ip=ip,
        event_type=LoginAttempt.EventType.LOGIN,
        success=False,
        created_at__gte=since,
    ).count()
    return count >= LOGIN_MAX_ATTEMPTS


def is_register_blocked(ip: str) -> bool:
    if not _is_rate_limited(ip):
        return False
    from .models import LoginAttempt
    since = timezone.now() - timedelta(minutes=REGISTER_WINDOW_MINUTES)
    count = LoginAttempt.objects.filter(
        ip=ip,
        event_type=LoginAttempt.EventType.REGISTER,
        created_at__gte=since,
    ).count()
    return count >= REGISTER_MAX_ATTEMPTS


def is_resend_blocked(ip: str) -> bool:
    if not _is_rate_limited(ip):
        return False
    from .models import LoginAttempt
    since = timezone.now() - timedelta(minutes=RESEND_WINDOW_MINUTES)
    count = LoginAttempt.objects.filter(
        ip=ip,
        event_type=LoginAttempt.EventType.RESEND,
        created_at__gte=since,
    ).count()
    return count >= RESEND_MAX_ATTEMPTS


def record_attempt(
    ip: str,
    event_type: str,
    email: str = '',
    success: bool = False,
    user=None,
    user_agent: str = '',
) -> None:
    from .models import LoginAttempt
    LoginAttempt.objects.create(
        ip=ip,
        event_type=event_type,
        email=email,
        success=success,
        user=user,
        user_agent=user_agent,
    )


def clear_failed_attempts(ip: str) -> None:
    from .models import LoginAttempt
    since = timezone.now() - timedelta(minutes=LOGIN_WINDOW_MINUTES)
    LoginAttempt.objects.filter(ip=ip, success=False, created_at__gte=since).delete()


def send_verification_email(user, request) -> None:
    """
    Создаёт токен верификации синхронно, затем отправляет письмо
    в фоновом потоке — HTTP-ответ не блокируется SMTP-запросом.
    При ошибке отправки пишет WARNING в лог (не бросает исключение).
    """
    import logging
    import threading
    from django.core.mail import send_mail
    from .models import EmailVerificationToken

    logger = logging.getLogger('modules.users')

    # Токен создаём синхронно — он нужен для построения ссылки.
    # Используем транзакцию + select_for_update чтобы исключить race condition
    # при двойном нажатии "Resend": второй запрос будет ждать пока первый завершится.
    from django.db import transaction
    with transaction.atomic():
        # select_for_update держит блокировку строки до конца транзакции,
        # исключая параллельный resend: второй запрос будет ждать первого.
        existing = EmailVerificationToken.objects\
            .select_for_update()\
            .filter(user=user)\
            .first()
        if existing:
            existing.token = uuid.uuid4()
            existing.created_at = timezone.now()
            existing.save(update_fields=['token', 'created_at'])
            token_obj = existing
        else:
            token_obj = EmailVerificationToken.objects.create(
                user=user,
                token=uuid.uuid4(),
                created_at=timezone.now(),
            )

    protocol = 'https' if request.is_secure() else 'http'
    domain = request.get_host()
    link = f'{protocol}://{domain}/auth/verify-email/{token_obj.token}/'

    subject = 'Подтвердите email — PSNGames'
    message = (
        f'Здравствуйте, {user.username}!\n\n'
        f'Для активации аккаунта перейдите по ссылке:\n{link}\n\n'
        f'Ссылка действительна 24 часа.\n\n'
        f'Если вы не регистрировались — проигнорируйте это письмо.\n\n'
        f'С уважением,\nКоманда PSNGames'
    )
    recipient = user.email

    def _send():
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=None,   # берёт DEFAULT_FROM_EMAIL из settings
                recipient_list=[recipient],
                fail_silently=False,
            )
            logger.info('Verification email sent to %s', recipient)
        except Exception:
            logger.warning(
                'Failed to send verification email to %s',
                recipient,
                exc_info=True,
            )

    thread = threading.Thread(target=_send, daemon=True, name='email-verify')
    thread.start()
