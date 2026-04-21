import re

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import validate_password
from .models import User

# Временные домены — регистрация с них запрещена
_DISPOSABLE_DOMAINS = {
    'mailinator.com', 'guerrillamail.com', 'tempmail.com', 'throwaway.email',
    'sharklasers.com', 'guerrillamailblock.com', 'grr.la', 'guerrillamail.info',
    'spam4.me', 'trashmail.com', 'yopmail.com', 'dispostable.com',
    'maildrop.cc', 'discard.email', 'fakeinbox.com', 'mailnull.com',
}


def _validate_email_format(email: str):
    pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        raise forms.ValidationError('Введите корректный email-адрес.')
    domain = email.split('@')[1].lower()
    if domain in _DISPOSABLE_DOMAINS:
        raise forms.ValidationError('Временные почтовые адреса не допускаются.')


class LoginForm(forms.Form):
    email = forms.EmailField(label='Email')
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._authenticated_user = None

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        _validate_email_format(email)
        return email

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password')

        if email and password:
            user = authenticate(username=email, password=password)
            if user is None:
                raise forms.ValidationError('Неверный email или пароль.')
            if not user.is_active:
                raise forms.ValidationError('Аккаунт заблокирован.')
            self._authenticated_user = user

        return cleaned_data

    def get_user(self):
        return self._authenticated_user


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label='Email')

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        _validate_email_format(email)
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Пользователь с таким email уже существует.')
        return email

    def clean_password1(self):
        password = self.cleaned_data.get('password1', '')
        # Строим временный инстанс чтобы UserAttributeSimilarityValidator
        # мог сравнить пароль с username/email до сохранения объекта.
        user = User(
            username=self.data.get('username', ''),
            email=self.data.get('email', ''),
        )
        try:
            validate_password(password, user=user)
        except forms.ValidationError as e:
            raise forms.ValidationError(e.messages)
        return password
