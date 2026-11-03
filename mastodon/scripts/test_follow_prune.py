#!/usr/bin/env python3
"""Tests for follow_prune.py: policy, server lookup, check and the apply loop, all against a mocked API (no network).
Run: python3 -m unittest -v test_follow_prune   (from the directory that holds both files)"""
import argparse
import csv
import datetime as dt
import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock
import urllib.error

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('fp', os.path.join(here, 'follow_prune.py'))
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)


def acct(**k):
    return dict({'acct': 'x@y.example', 'locked': False, 'statuses_count': 5, 'moved': None, 'suspended': False}, **k)


class Policy(unittest.TestCase):
    def d(self, **kw):
        base = dict(a=acct(), rank=1000, age=800, down=None, rel={}, lists=[])
        base.update(kw)
        r = fp.decide(**base)
        return r[0], r[1]

    def test_defaults_two_year_line_and_mutuals_protected(self):
        self.assertEqual(self.d(age=731), ('B silent 2y+', 'unfollow'))
        self.assertEqual(self.d(age=730), ('C silent 1-2y', 'keep'))
        self.assertEqual(self.d(age=500), ('C silent 1-2y', 'keep'))
        self.assertEqual(self.d(rel={'followed_by': True}), ('B silent 2y+', 'keep'))

    def test_dead_server_rules(self):
        self.assertEqual(self.d(down='dns', age=None, a=acct(statuses_count=0)), ('A server unreachable', 'unfollow'))
        self.assertEqual(self.d(down='dns', age=180), ('A server unreachable', 'keep'))
        self.assertEqual(self.d(down='dns', age=181), ('A server unreachable', 'unfollow'))
        self.assertEqual(self.d(down='dns', age=400, a=acct(locked=True)), ('A server unreachable', 'keep'))
        self.assertEqual(self.d(down='dns', age=400, lists=['virginia']), ('A server unreachable', 'unfollow'))

    def test_protections_for_the_silent_group(self):
        self.assertEqual(self.d(rank=10)[1], 'keep')
        self.assertEqual(self.d(rank=250)[1], 'unfollow')
        self.assertEqual(self.d(rank=249)[1], 'keep')
        for rel in ({'note': 'met at a conference'}, {'notifying': True}, {'endorsed': True}):
            self.assertEqual(self.d(rel=rel)[1], 'keep', rel)
        self.assertEqual(self.d(lists=['comedy'])[1], 'keep')
        for a in (acct(locked=True), acct(moved={'acct': 'n@z'}), acct(suspended=True)):
            self.assertEqual(self.d(a=a)[1], 'keep')

    def test_no_date_and_active_are_never_selected(self):
        self.assertEqual(self.d(age=None, a=acct(statuses_count=0)), ('D no post date', 'keep'))
        self.assertEqual(self.d(age=None), ('D no post date', 'keep'))
        self.assertEqual(self.d(age=20, a=acct(moved={'acct': 'n@z'})), ('E moved', 'keep'))

    def test_one_year_line_with_mutuals_pruned(self):
        old = fp.SILENT_DAYS, fp.PROTECT_MUTUALS
        fp.SILENT_DAYS, fp.PROTECT_MUTUALS = 365, False
        try:
            self.assertEqual(self.d(age=366), ('B silent 1y+', 'unfollow'))
            self.assertEqual(self.d(age=500), ('B silent 1y+', 'unfollow'))
            self.assertEqual(self.d(age=500, rel={'followed_by': True}), ('B silent 1y+', 'unfollow'))
            # every other protection still holds for a mutual
            self.assertEqual(self.d(age=500, rel={'followed_by': True}, a=acct(locked=True))[1], 'keep')
            self.assertEqual(self.d(age=500, rel={'followed_by': True}, lists=['comedy'])[1], 'keep')
            self.assertEqual(self.d(age=500, rel={'followed_by': True, 'note': 'friend'})[1], 'keep')
            self.assertEqual(self.d(age=500, rel={'followed_by': True}, rank=5)[1], 'keep')
            self.assertEqual(self.d(age=None, a=acct(statuses_count=0))[1], 'keep')
            self.assertEqual(self.d(down='tls', age=100)[1], 'keep')
        finally:
            fp.SILENT_DAYS, fp.PROTECT_MUTUALS = old
        self.assertEqual(self.d(age=500), ('C silent 1-2y', 'keep'))  # defaults restored


class Resp:
    def __init__(self, body):
        self.body = json.dumps(body).encode()

    def read(self, *a):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code, headers=None):
    return urllib.error.HTTPError('https://x', code, 'err', headers or {}, None)


class Lookup(unittest.TestCase):
    today = dt.date(2026, 10, 15)

    def run_lookup(self, *outcomes):
        seq = list(outcomes)

        def fake(req, timeout=0):
            o = seq.pop(0)
            if isinstance(o, Exception):
                raise o
            return Resp(o)
        with mock.patch('urllib.request.urlopen', fake), mock.patch('time.sleep'):
            return fp.lookup('s.example', 'user', 365, self.today)

    def test_branches(self):
        self.assertEqual(self.run_lookup({'last_status_at': '2023-01-01'}), ('agrees', '2023-01-01'))
        self.assertEqual(self.run_lookup({'last_status_at': '2026-09-01'}), ('stale', '2026-09-01'))
        self.assertEqual(self.run_lookup({'last_status_at': '2025-10-15'}), ('stale', '2025-10-15'))   # exactly on the line counts as recent
        self.assertEqual(self.run_lookup({'last_status_at': None}), ('agrees', 'no posts'))
        self.assertEqual(self.run_lookup(http_error(404)), ('unverified', 'HTTP 404'))
        self.assertEqual(self.run_lookup(OSError('boom')), ('unverified', 'no answer'))
        self.assertEqual(self.run_lookup(http_error(429, {'Retry-After': '1'}), {'last_status_at': '2020-01-01'}), ('agrees', '2020-01-01'))
        self.assertEqual(self.run_lookup(http_error(429), http_error(429)), ('unverified', 'HTTP 429'))


def write_run(tmp, rows, state):
    with open(os.path.join(tmp, 'review.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fp.CSV_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in fp.CSV_FIELDS})
    with open(os.path.join(tmp, 'state.json'), 'w') as f:
        json.dump(state, f)


def row(i, group='B silent 2y+', action='unfollow', server=None):
    return {'id': str(i), 'acct': f'u{i}@s{i}.example', 'server': server or f's{i}.example', 'group': group, 'action': action, 'reason': 'silent 800 d',
            'show_boosts': 'true', 'notify': 'false', 'languages': ''}


class FakeApi:
    calls, behavior, rel_following, following = [], {}, set(), 100

    def __init__(self, *a, **k):
        self.remaining = 999

    def request(self, method, path, params=None, retries=4):
        FakeApi.calls.append((method, path))
        if path == '/api/v1/accounts/verify_credentials':
            return {'id': '1', 'acct': 'me', 'following_count': FakeApi.following}, {}
        if method == 'POST' and path.endswith('/unfollow'):
            b = FakeApi.behavior.get(path.split('/')[-2], 'ok')
            if b == 'gone':
                raise fp.ApiError(404, 'not found')
            if b == 'error':
                raise fp.ApiError(500, 'boom')
            if b == 'forbidden':
                raise fp.ApiError(403, 'scope')
            return {'following': b == 'sticky', 'requested': False}, {}
        if path == '/api/v1/accounts/relationships':
            return [{'id': i, 'following': i in FakeApi.rel_following} for i in params['id[]']], {}
        raise AssertionError('unexpected call ' + path)


class Apply(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        FakeApi.calls, FakeApi.behavior, FakeApi.rel_following, FakeApi.following = [], {}, set(), 100
        self.p = [mock.patch.object(fp, 'Api', FakeApi), mock.patch.object(fp, 'probe_all', lambda d: {}), mock.patch('time.sleep')]
        for p in self.p:
            p.start()

    def tearDown(self):
        for p in self.p:
            p.stop()

    def args(self, **k):
        return argparse.Namespace(**dict(dict(dir=self.tmp, yes=True, batch=2, delay=0, pause=0, reserve=0, max=1500, skip_check=False), **k))

    def state(self, checked=True):
        return {'following_ids': [str(i) for i in range(100)], 'policy': {'silent_days': 730, 'prune_mutuals': False}, **({'checked': 'x'} if checked else {})}

    def log_rows(self):
        path = os.path.join(self.tmp, 'unfollowed.jsonl')
        return [json.loads(l) for l in open(path)] if os.path.exists(path) else []

    def unfollow_calls(self):
        return [c for c in FakeApi.calls if c[0] == 'POST']

    def test_happy_path_canary_then_batches_and_resume(self):
        write_run(self.tmp, [row(i) for i in range(1, 8)] + [row(50, action='keep')], self.state())
        fp.cmd_apply(self.args())
        self.assertEqual([r['status'] for r in self.log_rows()], ['unfollowed'] * 7)
        self.assertEqual(len(self.unfollow_calls()), 7)
        self.assertIn(('GET', '/api/v1/accounts/relationships'), FakeApi.calls)   # the canary was verified
        self.assertNotIn(('POST', '/api/v1/accounts/50/unfollow'), FakeApi.calls)  # keep rows are never touched
        before = len(FakeApi.calls)
        fp.cmd_apply(self.args())                                                  # resume: nothing left to do
        self.assertEqual(len(FakeApi.calls), before)

    def test_dry_run_changes_nothing(self):
        write_run(self.tmp, [row(i) for i in range(1, 4)], self.state())
        fp.cmd_apply(self.args(yes=False))
        self.assertEqual(self.unfollow_calls(), [])

    def test_requires_check_for_the_silent_group(self):
        write_run(self.tmp, [row(1), row(2)], self.state(checked=False))
        with self.assertRaises(SystemExit):
            fp.cmd_apply(self.args())
        self.assertEqual(self.unfollow_calls(), [])
        fp.cmd_apply(self.args(skip_check=True))
        self.assertEqual(len(self.unfollow_calls()), 2)

    def test_dead_server_group_needs_no_check(self):
        write_run(self.tmp, [row(1, group='A server unreachable')], self.state(checked=False))
        fp.cmd_apply(self.args())
        self.assertEqual(len(self.unfollow_calls()), 1)

    def test_a_server_that_came_back_keeps_its_row_and_the_csv_says_so(self):
        write_run(self.tmp, [row(1, group='A server unreachable', server='back.example'), row(2, group='A server unreachable', server='gone.example')], self.state(checked=False))
        with mock.patch.object(fp, 'probe_all', lambda d: {'back.example': 'up', 'gone.example': 'dns'}):
            fp.cmd_apply(self.args())
        self.assertEqual([c[1] for c in self.unfollow_calls()], ['/api/v1/accounts/2/unfollow'])
        out = {r['id']: r for r in csv.DictReader(open(os.path.join(self.tmp, 'review.csv'), newline='', encoding='utf-8'))}
        self.assertEqual((out['1']['action'], out['2']['action']), ('keep', 'unfollow'))
        self.assertTrue(out['1']['reason'].startswith('server answered again'))

    def test_dry_run_leaves_the_csv_alone_even_when_a_server_came_back(self):
        write_run(self.tmp, [row(1, group='A server unreachable', server='back.example')], self.state(checked=False))
        with mock.patch.object(fp, 'probe_all', lambda d: {'back.example': 'up'}):
            fp.cmd_apply(self.args(yes=False))
        out = list(csv.DictReader(open(os.path.join(self.tmp, 'review.csv'), newline='', encoding='utf-8')))
        self.assertEqual(out[0]['action'], 'unfollow')

    def test_canary_failure_stops_everything_else(self):
        write_run(self.tmp, [row(i) for i in range(1, 12)], self.state())
        FakeApi.rel_following = {'3'}
        with self.assertRaises(SystemExit):
            fp.cmd_apply(self.args())
        self.assertEqual(len(self.unfollow_calls()), 5)   # only the canary batch went out

    def test_stop_file_halts_before_any_call(self):
        write_run(self.tmp, [row(1), row(2)], self.state())
        open(os.path.join(self.tmp, 'STOP'), 'w').close()
        fp.cmd_apply(self.args())
        self.assertEqual(self.unfollow_calls(), [])

    def test_gone_accounts_count_as_done_and_errors_are_retried_next_run(self):
        write_run(self.tmp, [row(1), row(2), row(3)], self.state())
        FakeApi.behavior = {'2': 'gone', '3': 'error'}
        fp.cmd_apply(self.args())
        self.assertEqual({r['id']: r['status'] for r in self.log_rows()}, {'1': 'unfollowed', '2': 'gone', '3': 'error'})
        FakeApi.behavior = {}
        n = len(self.unfollow_calls())
        fp.cmd_apply(self.args())
        self.assertEqual(len(self.unfollow_calls()), n + 1)  # only the errored one

    def test_eight_failures_in_a_row_abort(self):
        write_run(self.tmp, [row(i) for i in range(1, 15)], self.state())
        FakeApi.behavior = {str(i): 'error' for i in range(1, 15)}
        with self.assertRaises(SystemExit):
            fp.cmd_apply(self.args())
        self.assertEqual(len(self.unfollow_calls()), 8)

    def test_a_still_followed_response_is_not_counted_as_done(self):
        write_run(self.tmp, [row(1)], self.state())
        FakeApi.behavior = {'1': 'sticky'}
        fp.cmd_apply(self.args(skip_check=True))
        self.assertEqual(self.log_rows()[0]['status'], 'still_following')

    def test_auth_failure_stops_immediately(self):
        write_run(self.tmp, [row(1), row(2)], self.state())
        FakeApi.behavior = {'1': 'forbidden'}
        with self.assertRaises(fp.ApiError):
            fp.cmd_apply(self.args())
        self.assertEqual(len(self.unfollow_calls()), 1)

    def test_following_count_drift_refuses(self):
        write_run(self.tmp, [row(1)], self.state())
        FakeApi.following = 400
        with self.assertRaises(SystemExit):
            fp.cmd_apply(self.args())
        self.assertEqual(self.unfollow_calls(), [])

    def test_max_guard(self):
        write_run(self.tmp, [row(i) for i in range(1, 6)], self.state())
        with self.assertRaises(SystemExit):
            fp.cmd_apply(self.args(max=3))


class Check(unittest.TestCase):
    def test_stale_rows_flip_to_keep_and_the_run_is_marked_checked(self):
        tmp = tempfile.mkdtemp()
        rows = [row(1, server='a.example'), row(2, server='a.example'), row(3, server='b.example'), row(4, group='A server unreachable', server='c.example')]
        write_run(tmp, rows, {'following_ids': [], 'policy': {'silent_days': 365, 'prune_mutuals': True}})
        verdicts = {'u1': ('agrees', '2020-01-01'), 'u2': ('stale', '2026-09-30'), 'u3': ('unverified', 'HTTP 404')}
        seen = []

        def fake_lookup(server, user, line, today):
            seen.append((server, user, line))
            return verdicts[user]
        with mock.patch.object(fp, 'lookup', fake_lookup), mock.patch('time.sleep'):
            fp.cmd_check(argparse.Namespace(dir=tmp, pace=0))
        out = {r['id']: r for r in csv.DictReader(open(os.path.join(tmp, 'review.csv'), newline='', encoding='utf-8'))}
        self.assertEqual([out[i]['action'] for i in '1234'], ['unfollow', 'keep', 'unfollow', 'unfollow'])
        self.assertIn('posted 2026-09-30 on its own server', out['2']['reason'])
        self.assertEqual(sorted(u for _, u, _ in seen), ['u1', 'u2', 'u3'])      # the dead-server row is not looked up
        self.assertTrue(all(line == 365 for _, _, line in seen))                    # the line comes from the build's policy
        self.assertTrue(json.load(open(os.path.join(tmp, 'state.json')))['checked'])


if __name__ == '__main__':
    unittest.main()
