import unittest
from types import SimpleNamespace
from unittest.mock import Mock, mock_open, patch

from downloader import download_file, get_filename_from_url


URL = 'https://example.invalid/export'


class FilenameTests(unittest.TestCase):
    def test_content_disposition(self):
        extended = "filename*=UTF-8'en'%E6%98%A5+%2520.csv"
        cases = [
            ('FileName="report.csv"', 'report.csv'),
            ("filename='report.csv'", 'report.csv'),
            ("FILENAME*=utf-8''report%20Q1.csv", 'report Q1.csv'),
            ('filename="O\'Brien; Q1.csv"', "O'Brien; Q1.csv"),
            ('filename="100%20+sales.csv"', '100%20+sales.csv'),
            ('filename=""; x-filename=wrong.csv', 'export'),
            (extended, '春+%20.csv'),
            (f'filename=old.csv; {extended}', '春+%20.csv'),
            (f'{extended}; filename=old.csv', '春+%20.csv'),
            ('x-filename=wrong.csv', 'export'),
            ('note="ignore; filename=wrong.csv"; filename = real.csv', 'real.csv'),
            ("filename*=UTF-8''%FF; filename=old.csv", 'old.csv'),
            ("filename*=UTF-8''bad%ZZ; filename=old.csv", 'old.csv'),
            ("filename*=missing; filename=old.csv", 'old.csv'),
        ]
        for parameter, expected in cases:
            with self.subTest(parameter=parameter):
                response = SimpleNamespace(headers={'Content-Disposition': f'attachment; {parameter}'})
                self.assertEqual(get_filename_from_url(URL, response), expected)

    @patch('downloader.requests.head')
    @patch('downloader.requests.get')
    def test_response_filename_precedence(self, get, head):
        head.return_value.headers = {'Content-Disposition': 'attachment; filename=head.csv'}
        for disposition, expected in [
            ('attachment; filename=final.csv', 'final.csv'),
            ('attachment', 'head.csv'),
        ]:
            with self.subTest(disposition=disposition), patch('builtins.open', mock_open()) as output:
                get.return_value = Mock(headers={'Content-Disposition': disposition})
                get.return_value.iter_content.return_value = [b'test']
                result = download_file(URL, '', max_retries=1)
                self.assertEqual(result['status'], 'completed')
                self.assertEqual(result['filename'], expected)
                output.assert_called_once_with(expected, 'wb')
