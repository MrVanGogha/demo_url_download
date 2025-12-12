import json
import time
import itertools
import re
import os
import datetime
import signal
import urllib.request
import urllib.error

def extract_url(s):
    m = re.findall(r'https?://[^\s`"]+', s)
    return m[0] if m else None

def load_urls(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    urls = []
    for s in data:
        u = extract_url(s)
        if u:
            urls.append(u)
    return urls

def write_results(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def post_json(endpoint, payload, headers, timeout):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(endpoint, data=data, headers=headers, method='POST')
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            t1 = time.time()
            status_code = resp.getcode()
            body_text = resp.read().decode('utf-8', errors='replace')
            return status_code, body_text, int((t1 - t0) * 1000), None
    except urllib.error.HTTPError as e:
        t1 = time.time()
        body_text = e.read().decode('utf-8', errors='replace') if e.fp else ''
        return e.code, body_text, int((t1 - t0) * 1000), str(e)
    except Exception as e:
        t1 = time.time()
        return None, '', int((t1 - t0) * 1000), str(e)

def main():
    list_path = os.path.join(os.path.dirname(__file__), 'bilibili.json')
    endpoint = 'http://172.21.43.125:7200/upload-task/url-file-upload'
    result_dir = os.path.dirname(list_path)
    current_date = datetime.datetime.now().date()
    result_path = os.path.join(result_dir, f'bilibili_upload_test_results_{current_date.isoformat()}.json')
    total_path = os.path.join(result_dir, 'bilibili_upload_test_results_total.json')
    urls = load_urls(list_path)
    if not urls:
        print('URL列表为空')
        return
    rate_windows = [(1200, 5)]
    url_iter = itertools.cycle(urls)
    window_iter = itertools.cycle(rate_windows)
    headers = {'accept': 'application/json', 'Content-Type': 'application/json'}
    stats = {'endpoint': endpoint, 'started_at': datetime.datetime.now().isoformat(), 'aggregate': {'total': 0, 'success': 0, 'error': 0}, 'logs': []}
    try:
        with open(total_path, 'r', encoding='utf-8') as f:
            total_stats = json.load(f)
    except Exception:
        total_stats = {'endpoint': endpoint, 'started_at': datetime.datetime.now().isoformat(), 'aggregate': {'total': 0, 'success': 0, 'error': 0}, 'logs': []}
    stop = {'flag': False}
    def handle_sigint(sig, frame):
        stop['flag'] = True
    signal.signal(signal.SIGINT, handle_sigint)
    try:
        signal.signal(signal.SIGTERM, handle_sigint)
    except Exception:
        pass
    while not stop['flag']:
        duration, count = next(window_iter)
        interval = duration / max(count, 1)
        for i in range(count):
            if stop['flag']:
                break
            now_date = datetime.datetime.now().date()
            if now_date != current_date:
                stats['ended_at'] = datetime.datetime.now().isoformat()
                write_results(result_path, stats)
                current_date = now_date
                result_path = os.path.join(result_dir, f'bilibili_upload_test_results_{current_date.isoformat()}.json')
                stats = {'endpoint': endpoint, 'started_at': datetime.datetime.now().isoformat(), 'aggregate': {'total': 0, 'success': 0, 'error': 0}, 'logs': []}
            url = next(url_iter)
            status_code, body_text, elapsed_ms, err = post_json(endpoint, {'url': url}, headers, 30)
            print(body_text if body_text else (err or ''))
            success = False
            message = None
            body_parsed = None
            if body_text:
                try:
                    body_parsed = json.loads(body_text)
                except Exception:
                    body_parsed = None
            if isinstance(body_parsed, dict):
                message = body_parsed.get('message') or body_parsed.get('msg')
                msg = (message or '')
                status_str = str(body_parsed.get('status') or '').lower()
                success = ('成功' in msg) or ('success' in msg.lower()) or (body_parsed.get('data') not in (None, {})) or bool(body_parsed.get('taskId')) or bool(body_parsed.get('id')) or (status_str in ('ok','success','created','queued')) or (body_parsed.get('code') in (0, 200))
            stats['aggregate']['total'] += 1
            if success:
                stats['aggregate']['success'] += 1
            else:
                stats['aggregate']['error'] += 1
            log_entry = {'ts': datetime.datetime.now().isoformat(), 'url': url, 'status_code': status_code, 'message': message, 'success': success, 'elapsed_ms': elapsed_ms}
            if body_parsed is not None:
                log_entry['response_body'] = body_parsed
            else:
                log_entry['response_body'] = body_text[:2000] if body_text else None
            if err:
                log_entry['error'] = err
            stats['logs'].append(log_entry)
            write_results(result_path, stats)
            total_stats['aggregate']['total'] += 1
            if success:
                total_stats['aggregate']['success'] += 1
            else:
                total_stats['aggregate']['error'] += 1
            total_stats.setdefault('logs', []).append(log_entry)
            write_results(total_path, total_stats)
            time.sleep(interval)
    stats['ended_at'] = datetime.datetime.now().isoformat()
    write_results(result_path, stats)
    total_stats['ended_at'] = datetime.datetime.now().isoformat()
    write_results(total_path, total_stats)

if __name__ == '__main__':
    main()