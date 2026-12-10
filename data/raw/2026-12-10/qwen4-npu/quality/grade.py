#!/usr/bin/env python3
"""Grade a complete UTF-8 output JSONL. Machine-readable report on stdout."""
import argparse
import ast
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / 'tasks.jsonl'
WORKER = ROOT / 'sandbox_worker.py'
LIMIT = 32768
FENCE = re.compile(r'^ *\x60{3}([A-Za-z0-9_-]*)[ \t]*\n(.*?)\n *\x60{3}[ \t]*$', re.S)
NUMBER = re.compile(r'[+-]?(?:(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')


class InvalidRun(ValueError):
    """The input or grading infrastructure cannot yield a quality score."""


def parse_json(text, **options):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError('duplicate JSON key')
            obj[key] = value
        return obj

    def finite(_):
        raise ValueError('non-finite JSON number')

    return json.loads(text, object_pairs_hook=unique, parse_constant=finite, **options)


def same(left, right):
    if type(left) in (int, Decimal) and type(right) in (int, Decimal):
        return left == right
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return left.keys() == right.keys() and all(same(left[k], right[k]) for k in left)
    if type(left) is list:
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    return left == right


def clean(text, kind):
    text = text.replace('\r\n', '\n').replace('\r', '\n').strip('\n')
    # Only remove a reasoning preamble, never tags in code, JSON strings or prose.
    while True:
        opening = re.match(r'\s*<think>', text, re.I)
        if not opening:
            break
        closing = re.search(r'</think>', text[opening.end():], re.I)
        if closing is None:
            raise ValueError('unterminated thinking tag')
        text = text[opening.end() + closing.end():].lstrip('\n')
    text = re.sub(r'^\s*</think>\s*', '', text, count=1, flags=re.I)
    block = FENCE.fullmatch(text.strip('\n'))
    if block:
        allowed = {'python': {'python', 'py'}, 'edit': {'python', 'py'}, 'json': {'json'}}
        if block[1].lower() not in {'', 'text', 'plaintext'} | allowed.get(kind, set()):
            raise ValueError('unexpected code fence language')
        text = block[2]
    return text if kind in ('python', 'edit') else text.strip()


def sandbox(request):
    args = [
        '/usr/bin/setpriv', '--no-new-privs', '/usr/bin/bwrap',
        '--unshare-all', '--unshare-user', '--disable-userns', '--assert-userns-disabled',
        '--cap-drop', 'ALL', '--die-with-parent', '--new-session', '--clearenv',
        '--setenv', 'LC_ALL', 'C.UTF-8',
        '--ro-bind', '/usr/bin/python3.12', '/usr/bin/python3.12',
        '--ro-bind', '/usr/lib/python3.12', '/usr/lib/python3.12',
        '--ro-bind', '/usr/lib/x86_64-linux-gnu', '/usr/lib/x86_64-linux-gnu',
        '--symlink', 'usr/lib', '/lib', '--ro-bind', '/usr/lib64', '/usr/lib64',
        '--symlink', 'usr/lib64', '/lib64', '--ro-bind', str(WORKER), '/worker.py',
        '--remount-ro', '/', '--', '/usr/bin/python3.12', '-IBS', '/worker.py',
    ]
    # A regular anonymous memory file, so RLIMIT_FSIZE also caps candidate output.
    # No host paths for output or temporary files enter the namespace.
    with os.fdopen(os.memfd_create('grader-stdout'), 'w+b') as out, \
         os.fdopen(os.memfd_create('grader-stderr'), 'w+b') as err:
        try:
            run = subprocess.run(args, input=json.dumps(request).encode(), stdout=out, stderr=err,
                                 timeout=4, check=False, env={'PATH': '/usr/bin:/bin'})
            status = run.returncode
        except subprocess.TimeoutExpired:
            status = None
        out.seek(0)
        data = out.read(LIMIT + 1)
        if not data.startswith(b'READY\n'):
            err.seek(0)
            raise InvalidRun('sandbox failed before evaluating code: ' +
                             err.read(400).decode(errors='replace'))
        if status is None:
            return {'error': 'wall timeout'}
        if status != 0:
            return {'error': 'worker exited during test (resource limit or exception)'}
        if len(data) >= LIMIT:
            return {'error': 'oversize test output'}
        try:
            result = parse_json(data[6:])
        except (ValueError, RecursionError):
            return {'error': 'invalid test result'}
        if not isinstance(result, dict):
            return {'error': 'invalid test result'}
        return result


def code_check(source, key):
    shape = None
    if 'prefix' in key:
        if not source.startswith(key['prefix']) or not source.endswith(key['suffix']):
            return 'changed or missing text outside the designated function body'
        # Only the trusted reference is parsed on the host. Candidate parsing is isolated.
        shape = [[type(n).__name__, getattr(n, 'name', None)] for n in ast.parse(key['reference']).body]
    for i, case in enumerate(key['cases'], 1):
        request = {'source': source, 'call': case['call'], 'args': case['args']}
        if shape is not None:
            request['shape'] = shape
        if key.get('unchanged_args'):
            request['return_args'] = True
        result = sandbox(request)
        prefix = f'hidden case {i}: '
        if 'error' in result:
            return prefix + str(result['error'])[:100]
        if 'value' not in result or not same(result['value'], case['expected']):
            return prefix + 'wrong return value or type'
        if request.get('return_args') and not same(result.get('args'), case['args']):
            return prefix + 'input changed'
    return None


def verdict(task, key, record):
    cap = record.get('max_tokens', task['max_tokens'])
    if type(cap) is not int or cap not in (task['max_tokens'], 2 * task['max_tokens']):
        raise InvalidRun('unexpected generation budget for ' + task['id'])
    tokens = record.get('tokens')
    if type(tokens) is not int or not 0 <= tokens <= cap:
        raise InvalidRun('invalid completion token count for ' + task['id'])
    finish = record.get('finish_reason')
    flag = record.get('truncated')
    if (flag is not None and type(flag) is not bool) or (finish is None and flag is None):
        raise InvalidRun('missing or invalid termination metadata for ' + task['id'])
    if finish not in (None, 'stop', 'eos', 'end_turn', 'length', 'max_tokens', 'context_length'):
        raise InvalidRun('unusable finish reason for ' + task['id'])
    if not isinstance(record.get('text'), str):
        raise InvalidRun('missing text for ' + task['id'])
    if flag or finish in ('length', 'max_tokens', 'context_length') or tokens == cap:
        return 'truncated', 'output/context limit indicated or token budget exhausted'
    kind = task['kind']
    reason = None
    try:
        answer = clean(record['text'], kind)
        if kind == 'fact':
            def name(value):
                return ' '.join(value.casefold().split()).removesuffix('.')
            if name(answer) not in {name(x) for x in [key['reference'], *key['aliases']]}:
                reason = 'name differs from accepted answer'
        elif kind == 'math':
            if not NUMBER.fullmatch(answer) or Decimal(answer.replace(',', '')) != Decimal(key['reference']):
                reason = 'not the exact requested number'
        elif kind == 'json':
            if not same(parse_json(answer, parse_float=Decimal), key['expected']):
                reason = 'JSON keys, value, type or array order differ'
        elif kind in ('python', 'edit'):
            reason = code_check(answer, key)
        else:
            raise InvalidRun('unknown task kind')
    except InvalidRun:
        raise
    except (ValueError, InvalidOperation, RecursionError, OverflowError) as exc:
        reason = 'invalid answer: ' + type(exc).__name__
    return ('fail', reason) if reason else ('pass', 'all checks passed')


def load_suite():
    tasks = [parse_json(line) for line in TASKS.read_text().splitlines()]
    keys = {t['id']: parse_json((ROOT / t['check']['key']).read_text()) for t in tasks}
    if len(keys) != len(tasks):
        raise InvalidRun('duplicate task ID')
    return tasks, keys


def read_run(path, tasks):
    rows = {}
    known = {t['id'] for t in tasks}
    for line_no, line in enumerate(path.read_bytes().splitlines(), 1):
        try:
            row = parse_json(line)
            if not isinstance(row, dict) or row.get('id') not in known or row['id'] in rows:
                raise ValueError('unknown, missing or duplicate task ID')
            rows[row['id']] = row
        except (ValueError, TypeError, RecursionError) as exc:
            raise InvalidRun(f'line {line_no}: {exc}') from exc
    if rows.keys() != known:
        raise InvalidRun('missing task IDs: ' + ', '.join(sorted(known - rows.keys())))
    return rows


def evaluate(path):
    tasks, keys = load_suite()
    rows = read_run(path, tasks)
    if sandbox({'probe': True}) != {'probe': True}:
        raise InvalidRun('sandbox preflight failed')
    scores = []
    counts = defaultdict(Counter)
    for task in tasks:
        tid, kind = task['id'], task['kind']
        status, reason = verdict(task, keys[tid], rows[tid])
        scores.append({'id': tid, 'kind': kind, 'status': status, 'reason': reason,
                       'tokens': rows[tid]['tokens'], 'max_tokens': rows[tid].get('max_tokens', task['max_tokens'])})
        for group in ('all', kind):
            counts[group][status] += 1
    totals = {k: {s: v[s] for s in ('pass', 'fail', 'truncated')} for k, v in counts.items()}
    return {'tasks_sha256': hashlib.sha256(TASKS.read_bytes()).hexdigest(),
            'input_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'totals': totals, 'tasks': scores}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', type=Path)
    try:
        print(json.dumps(evaluate(cli.parse_args().input), indent=2))
    except (OSError, InvalidRun, ValueError) as exc:
        sys.exit(f'INVALID RUN: {exc}')

