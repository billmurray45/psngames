import uuid
from datetime import timedelta

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch

from .models import User, EmailVerificationToken


def make_user(email='user@test.com', password='pass1234', is_verified=True):
    user = User.objects.create_user(username=email, email=email, password=password)
    user.is_verified = is_verified
    user.save()
    return user


# Login

class LoginViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('users:login')
        self.user = make_user()

    def test_get_not_allowed(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 405)

    def test_success(self):
        r = self.client.post(self.url, {'email': 'user@test.com', 'password': 'pass1234'})
        self.assertEqual(r.status_code, 200)
        self.assertJSONEqual(r.content, {'success': True})

    def test_wrong_password(self):
        r = self.client.post(self.url, {'email': 'user@test.com', 'password': 'wrong'})
        self.assertEqual(r.status_code, 400)
        data = r.json()
        self.assertFalse(data['success'])

    def test_authenticated_user_blocked(self):
        self.client.force_login(self.user)
        r = self.client.post(self.url, {'email': 'user@test.com', 'password': 'pass1234'})
        self.assertEqual(r.status_code, 403)


# Register

class RegisterViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('users:register')

    def test_get_not_allowed(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 405)

    @patch('modules.users.views.send_verification_email')
    def test_success_creates_unverified_user(self, mock_send_email):
        r = self.client.post(self.url, {
            'email': 'new@test.com',
            'username': 'newuser',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data['success'])
        user = User.objects.get(email='new@test.com')
        self.assertFalse(user.is_verified)
        mock_send_email.assert_called_once()

    def test_authenticated_user_blocked(self):
        user = make_user()
        self.client.force_login(user)
        r = self.client.post(self.url, {
            'email': 'another@test.com',
            'username': 'another',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertEqual(r.status_code, 403)

    def test_duplicate_email(self):
        make_user(email='dup@test.com')
        r = self.client.post(self.url, {
            'email': 'dup@test.com',
            'username': 'dupuser',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.json()['success'])


# Logout

class LogoutViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('users:logout')

    def test_get_not_allowed(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 405)

    def test_guest_redirects_to_login(self):
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 302)
        self.assertIn('login', r['Location'])

    def test_authenticated_can_logout(self):
        user = make_user()
        self.client.force_login(user)
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 302)


# Email Verification Token

class VerifyEmailViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = make_user(is_verified=False)

    def test_valid_token_verifies_user(self):
        token_obj = EmailVerificationToken.objects.create(user=self.user)
        url = reverse('users:verify_email', args=[token_obj.token])
        r = self.client.get(url)
        self.assertRedirects(r, '/auth/verify-email/success/', fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_verified)

    def test_invalid_token_redirects(self):
        url = reverse('users:verify_email', args=[uuid.uuid4()])
        r = self.client.get(url)
        self.assertRedirects(r, '/auth/verify-email/invalid/', fetch_redirect_response=False)

    def test_expired_token_redirects(self):
        token_obj = EmailVerificationToken.objects.create(user=self.user)
        token_obj.created_at = timezone.now() - timedelta(hours=25)
        token_obj.save()
        url = reverse('users:verify_email', args=[token_obj.token])
        r = self.client.get(url)
        self.assertRedirects(r, '/auth/verify-email/expired/', fetch_redirect_response=False)
        self.assertFalse(EmailVerificationToken.objects.filter(user=self.user).exists())


# Email Verification Sent

class EmailVerificationSentViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('users:verify_email_sent')

    def test_guest_redirects_to_index(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)

    def test_verified_user_redirects_to_index(self):
        user = make_user(is_verified=True)
        self.client.force_login(user)
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)

    def test_unverified_user_sees_page(self):
        user = make_user(is_verified=False)
        self.client.force_login(user)
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)


# Email Verified Success

class EmailVerifiedViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('users:verify_email_success')

    def test_guest_redirects(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)

    def test_no_session_flag_redirects(self):
        user = make_user(is_verified=True)
        self.client.force_login(user)
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)

    def test_one_time_access_with_session_flag(self):
        user = make_user(is_verified=True)
        self.client.force_login(user)
        session = self.client.session
        session['email_just_verified'] = True
        session.save()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)

    def test_second_visit_redirects(self):
        user = make_user(is_verified=True)
        self.client.force_login(user)
        session = self.client.session
        session['email_just_verified'] = True
        session.save()
        self.client.get(self.url)  # первый — ок
        r = self.client.get(self.url)  # второй — редирект
        self.assertEqual(r.status_code, 302)


# Resend Verification

class ResendVerificationViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('users:resend_verification')

    def test_guest_gets_401(self):
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 401)

    def test_verified_user_gets_403(self):
        user = make_user(is_verified=True)
        self.client.force_login(user)
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 403)

    @patch('modules.users.views.send_verification_email')
    def test_unverified_user_success(self, mock_send_email):
        user = make_user(is_verified=False)
        self.client.force_login(user)
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['success'])
        mock_send_email.assert_called_once()

    def test_throttle_resend(self):
        user = make_user(is_verified=False)
        EmailVerificationToken.objects.create(user=user)
        self.client.force_login(user)
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.json()['error'], 'Подождите минуту перед повторной отправкой.')


# Invalid / Expired pages

class VerificationErrorPagesTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_invalid_page_accessible_to_guest(self):
        r = self.client.get(reverse('users:verify_email_invalid'))
        self.assertEqual(r.status_code, 200)

    def test_expired_page_accessible_to_guest(self):
        r = self.client.get(reverse('users:verify_email_expired'))
        self.assertEqual(r.status_code, 200)

    def test_invalid_page_accessible_to_verified(self):
        user = make_user(is_verified=True)
        self.client.force_login(user)
        r = self.client.get(reverse('users:verify_email_invalid'))
        self.assertEqual(r.status_code, 200)


# Password Reset

class PasswordResetAccessTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('users:password_reset')

    def test_guest_can_access(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)

    def test_authenticated_user_redirected(self):
        user = make_user()
        self.client.force_login(user)
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)


class PasswordResetDoneAccessTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = '/auth/password-reset/done/'

    def test_without_session_flag_redirects(self):
        r = self.client.get(self.url)
        self.assertRedirects(r, reverse('users:password_reset'), fetch_redirect_response=False)

    def test_with_session_flag_shows_page(self):
        session = self.client.session
        session['password_reset_submitted'] = True
        session.save()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)


class PasswordResetCompleteAccessTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = '/auth/password-reset/complete/'

    def test_without_session_flag_redirects(self):
        r = self.client.get(self.url)
        self.assertRedirects(r, reverse('users:password_reset'), fetch_redirect_response=False)

    def test_with_session_flag_shows_page(self):
        session = self.client.session
        session['password_reset_complete'] = True
        session.save()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)


# Password Reset auto-verifies email

class PasswordResetConfirmVerifiesEmailTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = make_user(email='reset@test.com', is_verified=False)

    def test_password_reset_sets_is_verified(self):
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        from django.contrib.auth.tokens import default_token_generator

        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        url = f'/auth/password-reset/{uid}/{token}/'

        # Первый GET — Django валидирует токен и делает редирект на <uid>/set-password/
        r = self.client.get(url, follow=True)
        final_url = r.redirect_chain[-1][0] if r.redirect_chain else url

        r = self.client.post(final_url, {
            'new_password1': 'NewStrongPass123!',
            'new_password2': 'NewStrongPass123!',
        })
        self.assertEqual(r.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_verified)
