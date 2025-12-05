import json
import time
import itertools
import os
import datetime
import signal
import urllib.request
import urllib.error

def load_texts(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    texts = []
    for s in data:
        if isinstance(s, str) and s.strip():
            texts.append(s.strip())
    return texts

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
    list_path = r'd:\multi_modal\demo_url_download\douyin.json'
    endpoint = 'http://43.137.12.144:4325/douyin/link_detail'
    result_path = os.path.join(os.path.dirname(list_path), 'douyin_link_detail_test_results.json')
    texts = load_texts(list_path)
    if not texts:
        print('URL列表为空')
        return
    rate_windows = [(600, 5), (600, 10)]
    text_iter = itertools.cycle(texts)
    window_iter = itertools.cycle(rate_windows)
    headers = {'accept': 'application/json', 'Content-Type': 'application/json'}
    stats = {'endpoint': endpoint, 'started_at': datetime.datetime.utcnow().isoformat() + 'Z', 'aggregate': {'total': 0, 'success': 0, 'error': 0}, 'logs': []}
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
            text = next(text_iter)
            status_code, body_text, elapsed_ms, err = post_json(endpoint, {'text': text}, headers, 30)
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
                message = body_parsed.get('message')
                success = bool(message) and ('成功' in message)
            stats['aggregate']['total'] += 1
            if success:
                stats['aggregate']['success'] += 1
            else:
                stats['aggregate']['error'] += 1
            log_entry = {'ts': datetime.datetime.utcnow().isoformat() + 'Z', 'text': text, 'status_code': status_code, 'message': message, 'success': success, 'elapsed_ms': elapsed_ms}
            if body_parsed is not None:
                log_entry['response_body'] = body_parsed
            else:
                log_entry['response_body'] = body_text[:2000] if body_text else None
            if err:
                log_entry['error'] = err
            stats['logs'].append(log_entry)
            write_results(result_path, stats)
            time.sleep(interval)
    stats['ended_at'] = datetime.datetime.utcnow().isoformat() + 'Z'
    write_results(result_path, stats)

if __name__ == '__main__':
    main()