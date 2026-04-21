import uuid
from datetime import timedelta

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        EDITOR = 'editor', 'Редактор'
        CUSTOMER = 'customer', 'Покупатель'

    email = models.EmailField(unique=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(blank=True, null=True)
    whatsapp = models.CharField(max_length=20, blank=True)
    telegram = models.CharField(max_length=50, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    is_verified = models.BooleanField(default=False, verbose_name='Email подтверждён')

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.email


class LoginAttempt(models.Model):

    class EventType(models.TextChoices):
        LOGIN = 'login', 'Вход'
        REGISTER = 'register', 'Регистрация'
        RESEND = 'resend', 'Повторная отправка письма'

    user = models.ForeignKey(
        'User', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='login_history'
    )
    ip = models.GenericIPAddressField()
    email = models.EmailField(blank=True)
    user_agent = models.TextField(blank=True)
    event_type = models.CharField(
        max_length=10,
        choices=EventType.choices,
        default=EventType.LOGIN,
        verbose_name='Тип события',
    )
    success = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Попытка аутентификации'
        verbose_name_plural = 'Попытки аутентификации'
        indexes = [models.Index(fields=['ip', 'created_at'])]

    def __str__(self):
        status = 'успех' if self.success else 'неудача'
        return f'[{self.get_event_type_display()}] {self.ip} — {self.email} — {status}'


class EmailVerificationToken(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='email_token')
    token = models.UUIDField(default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Токен подтверждения email'
        verbose_name_plural = 'Токены подтверждения email'

    def is_expired(self) -> bool:
        return timezone.now() > self.created_at + timedelta(hours=24)

    def __str__(self):
        return f'{self.user.email} — {self.token}'
