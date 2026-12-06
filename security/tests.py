from datetime import timedelta
from importlib import import_module
from unittest.mock import patch
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from core.models import User
from .models import LoginAttempt


class LoginSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('login@example.test', 'Rotas!Solidarias2026', first_name='Pessoa', maior_de_16=True)

    def failed_login(self, url=None, email='login@example.test', ip='127.0.0.1'):
        return self.client.post(url or reverse('login'), {'username': email, 'password': 'invalida'}, REMOTE_ADDR=ip)

    def test_five_failures_lock_account_across_origins_then_expire(self):
        for _ in range(5):
            self.failed_login()
        self.assertEqual(LoginAttempt.objects.filter(failures=5).count(), 2)
        response = self.client.post(reverse('login'), {'username': self.user.email, 'password': 'Rotas!Solidarias2026'}, REMOTE_ADDR='127.0.0.2')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        LoginAttempt.objects.update(locked_until=timezone.now() - timedelta(seconds=1))
        response = self.client.post(reverse('login'), {'username': self.user.email, 'password': 'Rotas!Solidarias2026'})
        self.assertEqual(response.status_code, 302)

    def test_origin_limited_when_accounts_vary_and_admin_does_not_bypass(self):
        for i in range(5):
            self.failed_login('/admin/login/', email=f'missing{i}@example.test')
        response = self.client.post('/admin/login/', {'username': self.user.email, 'password': 'Rotas!Solidarias2026'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_invalid_and_inactive_account_failures_are_generic(self):
        invalid = self.failed_login(email='missing@example.test')
        self.user.is_active = False
        self.user.save()
        inactive = self.client.post(reverse('login'), {'username': self.user.email, 'password': 'Rotas!Solidarias2026'})
        expected = 'Não foi possível entrar. Confira suas credenciais ou tente novamente mais tarde.'
        self.assertContains(invalid, expected)
        self.assertContains(inactive, expected)

    def test_authenticated_pages_are_private_and_have_csp(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('availability'))
        self.assertIn('no-store', response.headers['Cache-Control'])
        self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertTrue(cookie['httponly'])
        self.assertEqual(cookie['samesite'], 'Lax')
        self.assertEqual(int(cookie['max-age']), 1800)

    def test_inactivity_expires_server_side_session(self):
        self.client.force_login(self.user)
        future = timezone.now() + timedelta(minutes=31)
        session_module = import_module(settings.SESSION_ENGINE)
        with patch.object(session_module.timezone, 'now', return_value=future):
            response = self.client.get(reverse('availability'))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    @override_settings(SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True)
    def test_https_cookie_flags(self):
        response = self.client.post(reverse('login'), {'username': self.user.email, 'password': 'Rotas!Solidarias2026'}, secure=True)
        self.assertTrue(response.cookies[settings.SESSION_COOKIE_NAME]['secure'])
