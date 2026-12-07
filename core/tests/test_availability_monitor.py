import json
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase

from scripts.check_availability import check


class ExternalAvailabilityTests(SimpleTestCase):
    healthy_payload = {
        'status': 'up',
        'database': 'ok',
        'service': 'semprejusto-conecta',
    }

    def probe(self, payload, final_url='https://example.test/healthz/'):
        response = MagicMock()
        response.__enter__.return_value = response
        response.status = 200
        response.read.return_value = json.dumps(payload).encode('utf-8')
        response.geturl.return_value = final_url
        with patch('scripts.check_availability.urlopen', return_value=response):
            return check('https://example.test')

    def test_valid_response_from_same_https_origin_reports_up(self):
        result = self.probe(self.healthy_payload)
        self.assertEqual(result['status'], 'UP')
        self.assertEqual(result['http_status'], 200)

    def test_non_object_json_reports_down_instead_of_crashing(self):
        for payload in ([], None, 'up', 200):
            with self.subTest(payload=payload):
                result = self.probe(payload)
                self.assertEqual(result['status'], 'DOWN')
                self.assertEqual(result['error'], 'ValueError')

    def test_redirect_must_preserve_https_and_original_host(self):
        for final_url in (
            'http://example.test/healthz/',
            'https://different.test/healthz/',
            'https://example.test:8443/healthz/',
        ):
            with self.subTest(final_url=final_url):
                result = self.probe(self.healthy_payload, final_url)
                self.assertEqual(result['status'], 'DOWN')
                self.assertEqual(result['error'], 'ValueError')
