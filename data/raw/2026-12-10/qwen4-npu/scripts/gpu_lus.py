"""Houdt de eigen llama-server op 127.0.0.1 bezig en logt per aanvraag de GPU-snelheid.

Alleen standaardbibliotheek. Praat uitsluitend met de EIGEN server op de opgegeven poort,
# [redacted]

Elke regel op stdout is JSON: start_unix, end_unix, decode_tps (timings.predicted_per_second),
predicted_n, prompt_tps, prompt_n, completion_tokens.
"""
import argparse
import http.client
import json
import signal
import sys
import time

parser = argparse.ArgumentParser()
parser.add_argument('--port', type=int, required=True)
parser.add_argument('--label', required=True)
parser.add_argument('--aantal', type=int, default=0, help='aantal aanvragen (0 = tot --duur verstreken is)')
parser.add_argument('--duur', type=float, default=0.0, help='maximale looptijd in seconden')
parser.add_argument('--max-tokens', type=int, default=128)
args = parser.parse_args()
if not 1024 < args.port < 65536:  # [redacted: one more refused port]
    parser.error('ongeldige poort')
if args.aantal <= 0 and args.duur <= 0:
    parser.error('geef --aantal of --duur')

stop = False


def _stop(signum, frame):
    global stop
    stop = True


signal.signal(signal.SIGTERM, _stop)
signal.signal(signal.SIGINT, _stop)

PROMPT = ('Write a long, detailed field journal about a small weather station near the Dutch coast. '
          'Describe the instruments, the daily routine and the changing tides.')
payload = json.dumps({
    'messages': [{'role': 'user', 'content': PROMPT}],
    'max_tokens': args.max_tokens, 'temperature': 0, 'seed': 42,
    'ignore_eos': True, 'cache_prompt': False, 'stream': False,
}).encode()

begin = time.time()
done = 0
while not stop:
    if args.aantal and done >= args.aantal:
        break
    if args.duur and time.time() - begin >= args.duur:
        break
    started = time.time()
    conn = http.client.HTTPConnection('127.0.0.1', args.port, timeout=300)
    try:
        conn.request('POST', '/v1/chat/completions', payload, {'Content-Type': 'application/json'})
        resp = conn.getresponse()
        body = resp.read()
        status = resp.status
    except (OSError, http.client.HTTPException) as exc:
        print(json.dumps({'label': args.label, 'start_unix': started, 'end_unix': time.time(),
                          'error': type(exc).__name__}), flush=True)
        sys.exit(2)
    finally:
        conn.close()
    ended = time.time()
    row = {'label': args.label, 'index': done, 'start_unix': started, 'end_unix': ended, 'http': status}
    if status == 200:
        reply = json.loads(body)
        t = reply.get('timings') or {}
        row.update(decode_tps=t.get('predicted_per_second'), predicted_n=t.get('predicted_n'),
                   prompt_tps=t.get('prompt_per_second'), prompt_n=t.get('prompt_n'),
                   completion_tokens=(reply.get('usage') or {}).get('completion_tokens'))
    else:
        row['error_body'] = body[:200].decode(errors='replace')
    print(json.dumps(row), flush=True)
    if status != 200:
        sys.exit(3)
    done += 1
