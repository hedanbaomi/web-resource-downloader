import os
import re
import uuid
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, unquote

import requests

from scraper import BROWSER_HEADERS

_active_tasks = {}
_task_lock = threading.Lock()


def _response_filename(response):
    if not response:
        return None

    header = response.headers.get('Content-Disposition', '')
    fallback = None
    # Consume quoted values of all parameters so embedded semicolons stay literal.
    for match in re.finditer(r';\s*([^;=\s]+)\s*=\s*("(?:\\.|[^"\\])*"|[^;]*)', header):
        key, value = match.groups()
        value = value.strip()
        if key.lower() == 'filename':
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = re.sub(r'\\(.)', r'\1', value[1:-1])
            fallback = value
        elif key.lower() == 'filename*':
            # RFC 6266 prefers a valid RFC 8187 extended value in either order.
            parts = value.split("'", 2)
            if len(parts) != 3 or parts[0].lower() != 'utf-8':
                continue
            if not re.fullmatch(r"(?:[a-zA-Z0-9!#$&+.^_`|~-]|%[0-9a-fA-F]{2})+", parts[2]):
                continue
            try:
                return unquote(parts[2], errors='strict')
            except UnicodeDecodeError:
                continue
    return fallback


def get_filename_from_url(url, response=None, *, fallback_response=None):
    filename = _response_filename(response) or _response_filename(fallback_response)

    if not filename:
        parsed = urlparse(url)
        path = unquote(parsed.path)
        filename = path.split('/')[-1] if '/' in path else path

    if not filename or filename.endswith('/'):
        filename = f'download_{uuid.uuid4().hex[:8]}'

    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    return filename


def _open_unique_file(directory, filename):
    base, ext = os.path.splitext(filename)
    counter = 1
    filepath = os.path.join(directory, filename)
    while True:
        try:
            return filepath, open(filepath, 'xb')
        except FileExistsError:
            filepath = os.path.join(directory, f"{base}_{counter}{ext}")
            counter += 1


def download_file(url, save_dir, max_retries=3, custom_headers=None):
    req_headers = {**BROWSER_HEADERS, **(custom_headers or {})}
    for attempt in range(max_retries):
        try:
            head_resp = requests.head(url, headers=req_headers, timeout=15, allow_redirects=True)
            resp = requests.get(url, headers=req_headers, timeout=60, allow_redirects=True, stream=True)
            resp.raise_for_status()

            filename = get_filename_from_url(url, resp, fallback_response=head_resp)
            filepath, output = _open_unique_file(save_dir, filename)
            downloaded = 0
            created = None
            try:
                with output:
                    created = os.fstat(output.fileno())
                    for chunk in resp.iter_content(chunk_size=8192):
                        if chunk:
                            output.write(chunk)
                            downloaded += len(chunk)
            except Exception:
                # The path may have been replaced while the response was streaming.
                try:
                    if created is not None and os.path.samestat(created, os.lstat(filepath)):
                        os.unlink(filepath)
                except FileNotFoundError:
                    pass
                raise

            return {
                'status': 'completed',
                'url': url,
                'filename': os.path.basename(filepath),
                'filepath': filepath,
                'size': downloaded,
            }
        except Exception as e:
            if attempt < max_retries - 1:
                continue
            return {
                'status': 'error',
                'url': url,
                'filename': filename if 'filename' in dir() else get_filename_from_url(url),
                'error': str(e),
            }


def register_task(task_id, total):
    with _task_lock:
        _active_tasks[task_id] = {
            'total': total,
            'completed': 0,
            'failed': 0,
            'results': [],
            'cancelled': False,
            'current_file': '',
            'status': 'running',
        }

        return _active_tasks[task_id]


def batch_download(task_id, resources, save_dir, max_workers=4):
    total = len(resources)
    task_info = get_task_info(task_id) or register_task(task_id, total)

    def do_download(resource):
        if task_info['cancelled']:
            return {'status': 'cancelled', 'url': resource['url'], 'filename': resource.get('name', '')}

        task_info['current_file'] = resource.get('name', resource['url'])
        custom_headers = resource.get('headers')
        result = download_file(resource['url'], save_dir, custom_headers=custom_headers)
        return result

    try:
        if task_info['cancelled']:
            task_info['status'] = 'cancelled'
            return
        os.makedirs(save_dir, exist_ok=True)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {}
            for idx, resource in enumerate(resources):
                future = executor.submit(do_download, resource)
                futures[future] = idx

            for future in as_completed(futures):
                result = future.result()
                # In-flight writes can finish after cancellation. Count their actual outcomes.
                if result['status'] == 'cancelled':
                    continue
                task_info['results'].append(result)

                if result['status'] == 'completed':
                    task_info['completed'] += 1
                elif result['status'] == 'error':
                    task_info['failed'] += 1

                current_count = task_info['completed'] + task_info['failed']
                progress_data = {
                    'current': current_count,
                    'total': total,
                    'filename': result.get('filename', ''),
                    'status': result['status'],
                    'completed_count': task_info['completed'],
                    'failed_count': task_info['failed'],
                    'message': f"下载完成: {result.get('filename', '')}" if result['status'] == 'completed' else f"下载失败: {result.get('error', '未知错误')}",
                }
                task_info.setdefault('progress_queue', []).append(progress_data)

        task_info['status'] = 'cancelled' if task_info['cancelled'] else 'completed'
    except Exception as e:
        task_info['status'] = 'error'
        task_info['error'] = str(e)


def cancel_task(task_id):
    with _task_lock:
        if task_id in _active_tasks:
            _active_tasks[task_id]['cancelled'] = True


def get_task_info(task_id):
    with _task_lock:
        return _active_tasks.get(task_id)


def pop_progress(task_id):
    with _task_lock:
        task_info = _active_tasks.get(task_id)
        if task_info and 'progress_queue' in task_info:
            items = task_info['progress_queue'][:]
            task_info['progress_queue'] = []
            return items
    return []
