import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock, patch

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
            with self.subTest(disposition=disposition), TemporaryDirectory() as directory:
                get.return_value = Mock(headers={'Content-Disposition': disposition})
                get.return_value.iter_content.return_value = [b'test']
                result = download_file(URL, directory, max_retries=1)
                self.assertEqual(result['status'], 'completed')
                self.assertEqual(result['filename'], expected)
                self.assertEqual((Path(directory) / expected).read_bytes(), b'test')

    @patch('downloader.requests.head', return_value=None)
    @patch('downloader.requests.get')
    def test_concurrent_same_name(self, get, head):
        workers = 6
        started = Barrier(workers)

        def response(url, **kwargs):
            stream = Mock(headers={'Content-Disposition': 'attachment; filename=report.csv'})

            def chunks(chunk_size):
                started.wait(timeout=5)
                yield url.encode()

            stream.iter_content = chunks
            return stream

        get.side_effect = response
        with TemporaryDirectory() as directory, ThreadPoolExecutor(max_workers=workers) as pool:
            original = Path(directory) / 'report.csv'
            original.write_bytes(b'original')
            urls = [f'{URL}/{i}' for i in range(workers)]
            futures = [pool.submit(download_file, url, directory, max_retries=1) for url in urls]
            results = [future.result() for future in futures]
            self.assertEqual(original.read_bytes(), b'original')
            self.assertEqual({r['filename'] for r in results}, {f'report_{i}.csv' for i in range(1, workers + 1)})
            for url, result in zip(urls, results):
                self.assertEqual(result['status'], 'completed')
                path = Path(result['filepath'])
                self.assertEqual(path, Path(directory) / result['filename'])
                self.assertEqual(path.read_bytes(), url.encode())

    @patch('downloader.requests.head', return_value=None)
    @patch('downloader.requests.get')
    def test_retry_removes_only_own_partial_file(self, get, head):
        def broken_stream():
            yield b'partial'
            raise OSError('interrupted')

        get.return_value.headers = {}
        get.return_value.iter_content.side_effect = [broken_stream(), [b'complete']]
        with TemporaryDirectory() as directory:
            original = Path(directory) / 'export'
            original.write_bytes(b'original')
            result = download_file(URL, directory, max_retries=2)
            self.assertEqual(result['filename'], 'export_1')
            self.assertEqual(original.read_bytes(), b'original')
            self.assertEqual((Path(directory) / 'export_1').read_bytes(), b'complete')
