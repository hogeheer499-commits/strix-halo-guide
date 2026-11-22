#!/usr/bin/env python3
"""Recheck the July API workload and today's Quick Start on an isolated server.

Requires the official 0.31.2 runtime and a freshly pulled model in the fixed
test directory. Never connects to the system Ollama port or model store.
"""
import csv
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import statistics
import subprocess
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
GUIDE = ROOT.parents[3]
# Separate test directory with the official runtime and model store; set it
# with STRIX_FRESH_STORE. The default keeps it away from the system Ollama store.
STORE = Path(os.environ.get('STRIX_FRESH_STORE', str(Path.home() / 'ollama-fresh-quickstart')))
BINARY = STORE / 'runtime/bin/ollama'
URL = 'http://127.0.0.1:11445'
MODEL = 'qwen3.6:35b-a3b'
PROMPT = 'Write exactly 128 tokens explaining why reproducible local AI benchmarks matter.'
spec = importlib.util.spec_from_file_location(
    'controlled', GUIDE / 'data/raw/2026-07-16/ollama-0311-0312-0320-controlled/run-controlled-compare.py')
controlled = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controlled)


def api(path, payload=None):
    request = urllib.request.Request(URL + path,
        data=None if payload is None else json.dumps(payload).encode(),
        headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


def save(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2) + '\n')


def stop_server():
    pid = int((STORE / 'server.pid').read_text())
    if Path(f'/proc/{pid}').exists():
        if Path(f'/proc/{pid}/exe').resolve() != BINARY:
            raise RuntimeError('PID identity mismatch; refusing to stop another process')
        os.killpg(pid, signal.SIGTERM)
        for _ in range(60):
            if not Path(f'/proc/{pid}/exe').exists():
                break
            time.sleep(0.5)
        else:
            raise RuntimeError('Isolated server did not stop')


def restart_quickstart():
    stop_server()
    env = os.environ.copy()
    overrides = {
        'OLLAMA_HOST': '127.0.0.1:11445', 'OLLAMA_MODELS': str(STORE / 'models'),
        'OLLAMA_VULKAN': '1', 'OLLAMA_IGPU_ENABLE': '1', 'HIP_VISIBLE_DEVICES': '-1',
        'OLLAMA_FLASH_ATTENTION': '1', 'OLLAMA_CONTEXT_LENGTH': '8192',
        'AMD_VULKAN_ICD': 'RADV',
        'VK_ICD_FILENAMES': '/usr/share/vulkan/icd.d/radeon_icd.json',
        'OLLAMA_NUM_PARALLEL': '1', 'OLLAMA_MAX_LOADED_MODELS': '1',
        'OLLAMA_NOPRUNE': '1', 'OLLAMA_NO_CLOUD': '1',
    }
    env.update(overrides)
    save('quickstart-environment.json', {
        k: v.replace(str(STORE), '<isolated-test-directory>') for k, v in overrides.items()})
    with (STORE / 'quickstart-server.log').open('w') as log:
        process = subprocess.Popen([str(BINARY), 'serve'], env=env,
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    (STORE / 'server.pid').write_text(str(process.pid))
    for _ in range(60):
        if process.poll() is not None:
            raise RuntimeError('Isolated Quick Start server exited')
        try:
            return api('/api/version')
        except OSError:
            time.sleep(0.5)
    raise RuntimeError('Isolated Quick Start server startup timeout')


def series(label, prompt, options, *, think=None):
    api('/api/generate', {'model': MODEL, 'keep_alive': 0})
    for _ in range(60):
        if not api('/api/ps')['models']:
            break
        time.sleep(0.5)
    else:
        raise RuntimeError('Model did not unload before cold run')
    hwmon, busy = controlled.locate_telemetry()
    controlled.wait_for_cooldown(hwmon)
    payload = {'model': MODEL, 'prompt': prompt, 'stream': False, 'options': options}
    if think is not None:
        payload['think'] = think
    save(label + '-request.json', payload)
    rows = []
    event = threading.Event()
    thread = threading.Thread(target=controlled.telemetry_loop,
        args=(ROOT / (label + '-telemetry.csv'), event, hwmon, busy), daemon=True)
    thread.start()
    try:
        for index in range(10):
            start = time.monotonic()
            reply = api('/api/generate', payload)
            wall = time.monotonic() - start
            save(f'{label}-run-{index}.json', reply)
            assert reply.get('done') is True and not reply.get('error'), reply
            for key in ['prompt_eval_count', 'prompt_eval_duration', 'eval_count', 'eval_duration']:
                assert type(reply.get(key)) is int and reply[key] > 0, key
            row = {
                'run': index, 'phase': 'cold' if index == 0 else 'warm', 'model': MODEL,
                'timestamp': dt.datetime.now().astimezone().isoformat(),
                'prompt_label': 'reproducible_local_ai_benchmarks' if prompt == PROMPT else 'hello_how_are_you',
                'wall_seconds': round(wall, 6),
                'prompt_eval_count': reply['prompt_eval_count'],
                'prompt_eval_duration_ns': reply['prompt_eval_duration'],
                'prompt_eval_tps': reply['prompt_eval_count'] * 1e9 / reply['prompt_eval_duration'],
                'eval_count': reply['eval_count'], 'eval_duration_ns': reply['eval_duration'],
                'eval_tps': reply['eval_count'] * 1e9 / reply['eval_duration'],
                'total_duration_ns': reply['total_duration'], 'load_duration_ns': reply['load_duration'],
                'done_reason': reply.get('done_reason'),
            }
            rows.append(row)
            print(label, index, round(row['eval_tps'], 2),
                'visible_chars', len(reply.get('response', '')), flush=True)
            time.sleep(2)
        save(label + '-ps.json', api('/api/ps'))
        result = subprocess.run([str(BINARY), 'ps'],
            env={**os.environ, 'OLLAMA_HOST': '127.0.0.1:11445', 'TERM': 'dumb', 'NO_COLOR': '1'},
            capture_output=True, text=True, check=True)
        (ROOT / (label + '-ps.txt')).write_text(result.stdout)
        assert '100% GPU' in result.stdout
    finally:
        event.set()
        thread.join(timeout=5)
    with (ROOT / (label + '-api-r10.csv')).open('w') as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    warm = rows[1:]
    return {'series': label, 'warm_repeats': 9,
        'cold_generation_tps': rows[0]['eval_tps'],
        'warm_generation_tps_mean': statistics.mean(r['eval_tps'] for r in warm),
        'warm_generation_tps_min': min(r['eval_tps'] for r in warm),
        'warm_generation_tps_max': max(r['eval_tps'] for r in warm),
        'warm_prompt_tps_mean': statistics.mean(r['prompt_eval_tps'] for r in warm)}


def acceptance():
    env = {**os.environ, 'OLLAMA_HOST': '127.0.0.1:11445',
        'PATH': str(BINARY.parent) + ':' + os.environ['PATH'],
        'CURL_HOME': str(STORE / 'curl-config')}
    (STORE / 'curl-config').mkdir(exist_ok=True)
    # Native curl connection routing, not a listener proxy or checker bypass.
    (STORE / 'curl-config/.curlrc').write_text('connect-to = "localhost:11434:127.0.0.1:11445"\n')
    smoke = subprocess.run(['bash', 'scripts/ollama_smoke.sh'], cwd=GUIDE,
        env=env, capture_output=True, text=True, timeout=600)
    (ROOT / 'smoke.txt').write_text(smoke.stdout + smoke.stderr + f'\nexit={smoke.returncode}\n')
    assert smoke.returncode == 0
    # Same existing isolated-acceptance route as the October 15 evidence bundle.
    command = "import sys; sys.path.insert(0, 'scripts'); import check_local_ai as c; c.PORT=11445; sys.exit(c.main(['answer']))"
    answer = subprocess.run(['python3', '-c', command], cwd=GUIDE,
        capture_output=True, text=True, timeout=240)
    (ROOT / 'answer.txt').write_text(
        'Imported unchanged check_local_ai.py; PORT=11445. Listener text below is hard-coded to 11434.\n'
        + answer.stdout + answer.stderr + f'\nexit={answer.returncode}\n')
    assert answer.returncode == 0 and 'STRIX_CHECK=391' in answer.stdout
    reply = api('/api/chat', {
        'model': MODEL, 'messages': [{'role': 'user', 'content':
            'Compute 17 * 23. Reply with exactly this format and no other text: STRIX_CHECK=<integer>'}],
        'think': False, 'stream': False,
        'options': {'num_ctx': 8192, 'temperature': 0, 'seed': 42, 'num_predict': 96}})
    save('terminal-answer.json', reply)
    assert reply['message']['content'].strip() == 'STRIX_CHECK=391'
    assert reply['done'] is True and reply['done_reason'] == 'stop'
    ps = subprocess.run([str(BINARY), 'ps'], env=env, capture_output=True, text=True, check=True)
    (ROOT / 'acceptance-ps.txt').write_text(ps.stdout)
    save('acceptance-ps.json', api('/api/ps'))
    assert '100% GPU' in ps.stdout
    prompt = 'Compute 17 * 23. Reply with exactly this format and no other text: STRIX_CHECK=<integer>'
    cli = subprocess.run([str(BINARY), 'run', MODEL, '--think=false', prompt],
        env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=240)
    (ROOT / 'terminal-cli-stderr.txt').write_text(cli.stderr)
    assert cli.returncode == 0 and cli.stdout.strip() == 'STRIX_CHECK=391', cli.stdout
    ps = subprocess.run([str(BINARY), 'ps'], env=env, capture_output=True, text=True, check=True)
    assert '100% GPU' in ps.stdout
    transcript = ('$ export OLLAMA_HOST=127.0.0.1:11445\n'
        '$ ollama --version\n' + subprocess.check_output([str(BINARY), '--version'], env=env, text=True)
        + '$ ollama run qwen3.6:35b-a3b --think=false \\\n'
        + '    "' + prompt + '"\n' + cli.stdout.strip() + '\n\n$ ollama ps\n' + ps.stdout)
    transcript = re.sub(r'\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))', '', transcript)
    (ROOT / 'terminal-transcript.txt').write_text(transcript)
    print('smoke exit=0; answer PASS; 100% GPU', flush=True)


def main():
    try:
        save('api-version.json', api('/api/version'))
        results = []
        results.append(series('historical-nodraft', PROMPT,
            {'num_predict': 128, 'temperature': 0, 'num_ctx': 2048, 'draft_num_predict': 0}))
        results.append(series('historical-tag-default', PROMPT,
            {'num_predict': 128, 'temperature': 0, 'num_ctx': 2048}))
        restart_quickstart()
        results.append(series('quickstart-tag-default', 'hello how are you', {'num_predict': 128}))
        results.append(series('quickstart-visible', 'hello how are you', {'num_predict': 128}, think=False))
        save('summary.json', results)
        acceptance()
    finally:
        stop_server()
        (ROOT / 'shutdown.txt').write_text('Isolated Ollama process group stopped.\n')


if __name__ == '__main__':
    main()
