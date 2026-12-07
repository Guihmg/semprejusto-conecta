import os
import subprocess
import sys
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.db import OperationalError
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.test import RequestFactory
from security.throttle import keys_for
from scripts.check_availability import main as run_monitor


class HealthTests(TestCase):
    def test_public_health_probes_database_without_exposing_users(self):
        response = self.client.get(reverse('health'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'up', 'database': 'ok', 'service': 'semprejusto-conecta'})
        self.assertEqual(response['Cache-Control'], 'no-store')

    @patch('core.views.connection.cursor', side_effect=OperationalError('password=secret-db-error'))
    def test_database_failure_reports_503_without_details(self, cursor):
        response = self.client.get(reverse('health'))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['status'], 'down')
        self.assertNotIn(b'secret-db-error', response.content)

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_internal_probe_is_exempt_but_login_redirects_to_https(self):
        self.assertEqual(self.client.get(reverse('health')).status_code, 200)
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 301)
        self.assertTrue(response['Location'].startswith('https://'))

    def test_health_rejects_writes(self):
        self.assertEqual(self.client.post(reverse('health')).status_code, 405)


class ProductionConfigTests(TestCase):
    def run_config(self, **changes):
        env = {key: value for key, value in os.environ.items() if not key.startswith(('DJANGO_', 'RENDER', 'DATABASE_URL'))}
        env.update(DJANGO_DEBUG='0', DJANGO_SECRET_KEY='production-test-key-' + 'x' * 60,
                   RENDER='true', RENDER_EXTERNAL_HOSTNAME='example.onrender.com',
                   DATABASE_URL='postgresql://test:pass@localhost/test?sslmode=require')
        env.update(changes)
        return subprocess.run([sys.executable, '-c',
            'from config import settings as s; '
            'assert not s.DEBUG; '
            'assert s.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"; '
            'assert s.ALLOWED_HOSTS == ["example.onrender.com"]; '
            'assert s.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https"); '
            'assert s.CSRF_TRUSTED_ORIGINS == ["https://example.onrender.com"]; '
            'assert s.SESSION_COOKIE_SECURE and s.CSRF_COOKIE_SECURE'],
            cwd=Path(__file__).resolve().parents[2], env=env, capture_output=True, text=True)

    def test_render_configures_postgres_https_and_exact_host(self):
        result = self.run_config()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_render_rejects_ephemeral_sqlite(self):
        result = self.run_config(DATABASE_URL='')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Render exige DATABASE_URL', result.stderr)


class ProxyThrottleTests(TestCase):
    @override_settings(ON_RENDER=True)
    def test_render_uses_rightmost_client_and_ignores_spoofed_prefix(self):
        factory = RequestFactory()
        first = factory.get('/', HTTP_X_FORWARDED_FOR='192.0.2.5, 198.51.100.8', REMOTE_ADDR='10.0.0.1')
        spoof = factory.get('/', HTTP_X_FORWARDED_FOR='203.0.113.6, 198.51.100.8', REMOTE_ADDR='10.0.0.1')
        other = factory.get('/', HTTP_X_FORWARDED_FOR='198.51.100.9', REMOTE_ADDR='10.0.0.1')
        self.assertEqual(keys_for(first, 'a@example.test'), keys_for(spoof, 'a@example.test'))
        self.assertNotEqual(keys_for(first, 'a@example.test')[1], keys_for(other, 'a@example.test')[1])

    @override_settings(ON_RENDER=False)
    def test_other_hosts_ignore_forwarded_header(self):
        factory = RequestFactory()
        first = factory.get('/', HTTP_X_FORWARDED_FOR='198.51.100.8', REMOTE_ADDR='192.0.2.5')
        other = factory.get('/', HTTP_X_FORWARDED_FOR='198.51.100.9', REMOTE_ADDR='192.0.2.5')
        self.assertEqual(keys_for(first, 'a@example.test'), keys_for(other, 'a@example.test'))


class AvailabilityMonitorTests(SimpleTestCase):
    def run_probe(self, status):
        with TemporaryDirectory() as directory:
            output = Path(directory) / 'result.json'
            probe = {'status': status, 'url': 'https://example.test/healthz/', 'checked_at': 'test', 'response_ms': 1}
            with patch('sys.argv', ['check', '--url', 'https://example.test', '--output', str(output)]), \
                 patch('scripts.check_availability.check', return_value=probe), \
                 patch('scripts.check_availability.time.sleep'), \
                 patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': ''}), redirect_stdout(io.StringIO()):
                code = run_monitor()
            return code, json.loads(output.read_text(encoding='utf-8'))

    def test_up_is_success_and_report_can_be_serialized(self):
        code, result = self.run_probe('UP')
        self.assertEqual(code, 0)
        self.assertEqual(len(result['attempts']), 1)

    def test_down_exhausts_retries_and_fails_the_workflow(self):
        code, result = self.run_probe('DOWN')
        self.assertEqual(code, 1)
        self.assertEqual(len(result['attempts']), 3)
