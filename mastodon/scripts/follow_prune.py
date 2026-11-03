#!/usr/bin/env python3
"""Prune a Mastodon account's follows in two steps: build a reviewable CSV (read-only), then unfollow in rate-limited batches.

  follow_prune.py build  --dir RUN [--silent-days N] [--prune-mutuals]
                                             read-only: fetch follows, probe servers, read relationships and lists, write review.csv
  follow_prune.py check  --dir RUN           read-only: ask each selected account's own server when it last posted, keep any that posted since
  follow_prune.py apply  --dir RUN [--yes]   unfollow the rows marked action=unfollow; without --yes it only prints the plan
  follow_prune.py verify --dir RUN           re-read the follows, compare with the plan, write undo-following.csv

Edit review.csv between build and apply to change any decision (action = unfollow or keep). apply is resumable: it skips ids
already in unfollowed.jsonl. Create a file named STOP in RUN to halt after the current request.
Undo: Mastodon > Preferences > Import and export > Import, type "Following list", mode Merge, file undo-following.csv.
Token: ~/.hermes/secrets/mastodon_token (needs the read and write scopes). Standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

INSTANCE = 'https://your-instance.example'
TOKEN_FILE = os.path.expanduser('~/.hermes/secrets/mastodon_token')
UA = 'Mozilla/5.0 (follow-prune; run by the instance admin)'

# Policy knobs, in days of silence as the instance sees it (Account.last_status_at).
DEAD_SERVER_SILENT_DAYS = 180  # an account on an unreachable server must also have been quiet this long
SILENT_DAYS = 730              # live server: silent at least this long to be selected
CANDIDATE_MIN_DAYS = 365       # listed for review from here on, but only SILENT_DAYS is selected
RECENT_FOLLOWS_KEPT = 250      # the newest follows are kept whatever their activity
PROTECT_MUTUALS = True         # a silent account that follows you back is kept (build --prune-mutuals turns this off)

CSV_FIELDS = ['group', 'action', 'reason', 'acct', 'display_name', 'url', 'server', 'last_post', 'days_silent', 'statuses_count',
              'followers_count', 'locked', 'bot', 'mutual', 'moved_to', 'lists', 'note', 'notify', 'show_boosts', 'languages',
              'follow_rank', 'id']


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


class ApiError(Exception):
    def __init__(self, status, text):
        super().__init__(f'HTTP {status}: {text}')
        self.status = status


class Api:
    """Bearer-token client that reads the rate-limit headers and pauses before the budget runs out."""

    def __init__(self, base, token, reserve=60):
        self.base, self.token, self.reserve = base.rstrip('/'), token, reserve
        self.remaining = None
        self.reset_at = None

    def _note(self, headers):
        try:
            if headers.get('X-RateLimit-Remaining') is not None:
                self.remaining = int(headers['X-RateLimit-Remaining'])
            if headers.get('X-RateLimit-Reset'):
                self.reset_at = dt.datetime.fromisoformat(headers['X-RateLimit-Reset'].replace('Z', '+00:00'))
        except (ValueError, TypeError):
            pass

    def _seconds_to_reset(self, default):
        if not self.reset_at:
            return default
        return max(5.0, (self.reset_at - dt.datetime.now(dt.timezone.utc)).total_seconds() + 1)

    def request(self, method, path, params=None, retries=4):
        url = self.base + path + ('?' + urllib.parse.urlencode(params, doseq=True) if params else '')
        body = b'' if method == 'POST' else None
        for attempt in range(retries):
            if self.remaining is not None and self.remaining < self.reserve:
                wait = min(self._seconds_to_reset(60), 330)
                log(f'rate limit: {self.remaining} calls left, waiting {wait:.0f}s for the window to reset')
                time.sleep(wait)
                self.remaining = None
            req = urllib.request.Request(url, data=body, method=method, headers={
                'Authorization': 'Bearer ' + self.token, 'User-Agent': UA, 'Accept': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    self._note(r.headers)
                    return json.load(r), r.headers
            except urllib.error.HTTPError as e:
                self._note(e.headers)
                if e.code == 429 and attempt < retries - 1:
                    wait = min(self._seconds_to_reset(60), 330)
                    log(f'429 from the server, waiting {wait:.0f}s')
                    time.sleep(wait)
                    continue
                if e.code >= 500 and attempt < retries - 1:
                    time.sleep(3 * 2 ** attempt)
                    continue
                raise ApiError(e.code, e.read()[:200].decode('utf-8', 'replace'))
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if attempt < retries - 1:
                    time.sleep(3 * 2 ** attempt)
                    continue
                raise ApiError(0, str(e))


def read_token():
    with open(TOKEN_FILE) as f:
        return f.read().strip()


def next_link(header):
    m = re.search(r'<([^>]+)>;\s*rel="next"', header or '')
    return m.group(1) if m else None


def get_all(api, path, params=None, pause=0.25):
    out, query = [], dict(params or {})
    while True:
        data, headers = api.request('GET', path, query)
        out.extend(data)
        nxt = next_link(headers.get('Link'))
        if not nxt:
            return out
        u = urllib.parse.urlparse(nxt)  # only the path and query are used: the host stays the configured instance
        path, query = u.path, urllib.parse.parse_qs(u.query)
        time.sleep(pause)


def probe(args):
    """One request per server: a 4xx still means a live server answered; 5xx (incl. Cloudflare 52x/530) means the origin is failing."""
    domain, timeout = args
    try:
        req = urllib.request.Request(f'https://{domain}/.well-known/nodeinfo', headers={'User-Agent': UA, 'Accept': '*/*'})
        with urllib.request.urlopen(req, timeout=timeout):
            return domain, 'up'
    except urllib.error.HTTPError as e:
        return domain, 'up' if e.code < 500 else 'erroring'
    except urllib.error.URLError as e:
        r = str(e.reason).lower()
        if any(k in r for k in ('name or service', 'nodename', 'no address', 'resolve')):
            return domain, 'dns'
        if any(k in r for k in ('ssl', 'certificate', 'tls')):
            return domain, 'tls'
        return domain, 'timeout'
    except Exception:
        return domain, 'timeout'


def probe_all(domains):
    """Two passes: anything that failed gets a second try with a longer timeout before it counts as down."""
    with ThreadPoolExecutor(24) as ex:
        status = dict(ex.map(probe, [(d, 8) for d in domains]))
    failed = [d for d, s in status.items() if s != 'up']
    with ThreadPoolExecutor(12) as ex:
        status.update(dict(ex.map(probe, [(d, 20) for d in failed])))
    return status


def age_of(a, today):
    s = a.get('last_status_at')
    return None if not s else (today - dt.date.fromisoformat(s[:10])).days


def decide(a, rank, age, down, rel, lists):
    """(group, action, reason) for a remote account that is a candidate. Selection is conservative; each protection below is a keep."""
    silent = 'no post date' if age is None else f'silent {age} d'
    moved = a.get('moved')
    if down and (age is None or age > DEAD_SERVER_SILENT_DAYS):
        group, why = 'A server unreachable', f'server never answered ({down}); {silent}'
    elif down:
        return 'A server unreachable', 'keep', f'server never answered ({down}) but posted {age} d ago: may be an outage'
    elif age is not None and age > SILENT_DAYS:
        group, why = f'B silent {SILENT_DAYS // 365}y+', silent
    elif age is not None and age > CANDIDATE_MIN_DAYS:
        return 'C silent 1-2y', 'keep', f'{silent} (under the {SILENT_DAYS} d line)'
    elif age is None:
        never = not a.get('statuses_count')
        return 'D no post date', 'keep', 'never posted (0 statuses)' if never else 'no post date although it has posted'
    else:
        return 'E moved', 'keep', 'moved to ' + moved['acct'] if moved else 'active'
    keep = []
    if a.get('suspended'):
        keep.append('suspended by your instance')
    if a.get('locked'):
        keep.append('locked: an unfollow needs their approval to undo')
    if moved:
        keep.append('moved to ' + moved['acct'])
    if group.startswith('B'):
        if rel.get('followed_by') and PROTECT_MUTUALS:
            keep.append('mutual')
        if rel.get('endorsed'):
            keep.append('endorsed')
        if lists:
            keep.append('in list: ' + ', '.join(lists))
        if rel.get('note'):
            keep.append('has a private note')
        if rel.get('notifying'):
            keep.append('notifications on')
        if rank < RECENT_FOLLOWS_KEPT:
            keep.append('followed recently')
    return (group, 'keep', '; '.join(keep) + ' | ' + why) if keep else (group, 'unfollow', why)


def cell(s):
    s = '' if s is None else str(s).replace('\r', ' ').replace('\n', ' ')
    return "'" + s if s[:1] in ('=', '+', '-', '@') else s


def bucket(reason):
    first = reason.split(' | ')[0]
    return [re.sub(r'^(in list|moved to|server never answered|silent \d+ d).*', lambda m: m.group(1), t.strip()) for t in first.split(';')]


def write_review(path, rows):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def write_private(path, text):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def cmd_build(args):
    run = args.dir
    os.makedirs(run, mode=0o700, exist_ok=True)
    api = Api(INSTANCE, read_token())
    me, _ = api.request('GET', '/api/v1/accounts/verify_credentials')
    log('account', me['acct'], '| following_count', me['following_count'])
    following = get_all(api, f"/api/v1/accounts/{me['id']}/following", {'limit': 80})
    log('fetched', len(following), 'follows')
    if abs(len(following) - me['following_count']) > max(10, 0.02 * me['following_count']):
        sys.exit('the fetched list does not match following_count; refusing to continue')
    today = dt.date.today()
    rank = {a['id']: i for i, a in enumerate(following)}  # 0 = followed most recently
    remote = [a for a in following if '@' in a['acct']]
    local = len(following) - len(remote)
    domain = lambda a: a['acct'].split('@', 1)[1].lower()
    domains = sorted({domain(a) for a in remote})
    status = probe_all(domains)
    down = {d: s for d, s in status.items() if s != 'up'}
    log(f'probed {len(domains)} servers: {len(down)} never answered', dict(Counter(down.values())))
    cand = [a for a in remote if domain(a) in down or age_of(a, today) is None or age_of(a, today) > CANDIDATE_MIN_DAYS or a.get('moved')]
    rels = {}
    ids = [a['id'] for a in cand]
    for i in range(0, len(ids), 40):
        data, _ = api.request('GET', '/api/v1/accounts/relationships', {'id[]': ids[i:i + 40], 'with_suspended': 'true'})
        rels.update({r['id']: r for r in data})
        time.sleep(0.25)
    in_list = defaultdict(list)
    lists, _ = api.request('GET', '/api/v1/lists')
    for lst in lists:
        for m in get_all(api, f"/api/v1/lists/{lst['id']}/accounts", {'limit': 0}):
            in_list[m['id']].append(lst['title'])
        time.sleep(0.25)
    log(f'{len(cand)} candidates; relationships {len(rels)}; {len(lists)} lists read')
    rows = []
    for a in cand:
        age = age_of(a, today)
        rel = rels.get(a['id'], {})
        group, action, reason = decide(a, rank[a['id']], age, down.get(domain(a)), rel, in_list.get(a['id'], []))
        rows.append({
            'group': group, 'action': action, 'reason': reason, 'acct': a['acct'], 'display_name': cell(a.get('display_name'))[:60],
            'url': a['url'], 'server': domain(a), 'last_post': a.get('last_status_at') or '', 'days_silent': '' if age is None else age,
            'statuses_count': a.get('statuses_count', 0), 'followers_count': a.get('followers_count', 0), 'locked': str(a.get('locked', False)).lower(),
            'bot': str(a.get('bot', False)).lower(), 'mutual': str(bool(rel.get('followed_by'))).lower(),
            'moved_to': (a.get('moved') or {}).get('acct', ''), 'lists': '; '.join(in_list.get(a['id'], [])), 'note': cell(rel.get('note'))[:80],
            'notify': str(bool(rel.get('notifying'))).lower(), 'show_boosts': str(rel.get('showing_reblogs', True)).lower(),
            'languages': ','.join(rel.get('languages') or []), 'follow_rank': rank[a['id']], 'id': a['id']})
    rows.sort(key=lambda r: (r['group'], r['action'] != 'unfollow', -(r['days_silent'] if r['days_silent'] != '' else 99999)))
    path = os.path.join(run, 'review.csv')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()
        w.writerows(rows)
    write_private(os.path.join(run, 'state.json'), json.dumps({
        'built': dt.datetime.now().isoformat(timespec='seconds'), 'account': me['acct'], 'me_id': me['id'],
        'following_ids': [a['id'] for a in following], 'servers_down': down,
        'policy': {'silent_days': SILENT_DAYS, 'prune_mutuals': not PROTECT_MUTUALS}}))
    print(f'\npolicy: silent {SILENT_DAYS}+ days on live servers, mutuals {"pruned" if not PROTECT_MUTUALS else "protected"}')
    print(f'local members left alone: {local} | remote follows: {len(remote)} | rows in review.csv: {len(rows)}')
    for (g, act), n in sorted(Counter((r['group'], r['action']) for r in rows).items()):
        print(f'  {g:22} {act:9} {n:5}')
    why = Counter(b for r in rows if r['action'] == 'keep' and r['group'][0] in 'AB' for b in bucket(r['reason']))
    print('kept although eligible (A and B), by reason:', dict(why.most_common()))
    print('selected for unfollow:', sum(1 for r in rows if r['action'] == 'unfollow'), '->', path)


def load_log(path):
    done = {}
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                j = json.loads(line)
                done[j['id']] = j['status']
    return done


def unfollow_one(api, r):
    try:
        rel, _ = api.request('POST', f"/api/v1/accounts/{r['id']}/unfollow")
    except ApiError as e:
        if e.status in (401, 403):
            raise
        return ('gone' if e.status == 404 else 'error'), str(e)
    return ('unfollowed' if rel.get('following') is False and not rel.get('requested') else 'still_following'), ''


def cmd_apply(args):
    run = args.dir
    with open(os.path.join(run, 'review.csv'), newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    log_path = os.path.join(run, 'unfollowed.jsonl')
    done = load_log(log_path)
    todo = [r for r in rows if r['action'] == 'unfollow' and done.get(r['id']) not in ('unfollowed', 'gone')]
    log(f'{len(todo)} accounts to unfollow ({len(done)} already in the log)')
    if not todo:
        return
    if len(todo) > args.max:
        sys.exit(f'{len(todo)} is more than --max {args.max}; refusing')
    a_domains = sorted({r['server'] for r in todo if r['group'].startswith('A')})
    if a_domains:
        back = {d for d, s in probe_all(a_domains).items() if s == 'up'}
        if back:
            log(f'{len(back)} of {len(a_domains)} unreachable servers answer now; their accounts are kept')
            for r in todo:
                if r['group'].startswith('A') and r['server'] in back:
                    r['action'], r['reason'] = 'keep', 'server answered again when the unfollow ran | ' + r['reason']
            todo = [r for r in todo if r['action'] == 'unfollow']
            if args.yes:  # keep the CSV truthful about what was done (the dicts are shared with `rows`)
                write_review(os.path.join(run, 'review.csv'), rows)
    eta = len(todo) * args.delay + (len(todo) / args.batch) * args.pause
    log(f'plan: {len(todo)} unfollows, batches of {args.batch}, {args.delay}s between calls, {args.pause}s between batches, about {eta / 60:.0f} min')
    if not args.yes:
        log('dry run (no --yes): nothing was changed')
        return
    api = Api(INSTANCE, read_token(), reserve=args.reserve)
    me, _ = api.request('GET', '/api/v1/accounts/verify_credentials')
    with open(os.path.join(run, 'state.json')) as f:
        state = json.load(f)
    planned = len(state['following_ids'])
    if any(r['group'].startswith('B') for r in todo) and not state.get('checked') and not args.skip_check:
        sys.exit("run check first: it asks each selected account's own server whether it posted recently (or pass --skip-check)")
    if abs(me['following_count'] - planned - 0) > 100 + len(done):
        sys.exit(f"following_count {me['following_count']} has drifted from the plan ({planned}); rebuild the review list")
    log('following_count before:', me['following_count'])
    out = open(log_path, 'a', encoding='utf-8')
    counts, streak, i, sizes = Counter(), 0, 0, [5]  # the first batch is a canary of 5
    while i < len(todo):
        n = sizes.pop(0) if sizes else args.batch
        batch, i = todo[i:i + n], i + n
        for r in batch:
            if os.path.exists(os.path.join(run, 'STOP')):
                log('STOP file found, halting')
                return
            status, detail = unfollow_one(api, r)
            counts[status] += 1
            streak = 0 if status in ('unfollowed', 'gone') else streak + 1
            out.write(json.dumps({'ts': dt.datetime.now().isoformat(timespec='seconds'), 'id': r['id'], 'acct': r['acct'], 'group': r['group'],
                                  'status': status, 'detail': detail, 'show_boosts': r['show_boosts'], 'notify': r['notify'],
                                  'languages': r['languages']}) + '\n')
            out.flush()
            if streak >= 8:
                sys.exit('8 failures in a row, stopping')
            time.sleep(args.delay)
        if counts['canary_checked'] == 0:  # prove the first batch really changed the relationship before going on
            data, _ = api.request('GET', '/api/v1/accounts/relationships', {'id[]': [r['id'] for r in batch]})
            if any(rel['following'] for rel in data):
                sys.exit('canary failed: some of the first accounts are still followed, stopping')
            counts['canary_checked'] = 1
            log('canary batch verified through the relationships endpoint')
        log(f"progress {min(i, len(todo))}/{len(todo)} | " + ' '.join(f'{k}={v}' for k, v in counts.items() if k != 'canary_checked') + f' | calls left in window: {api.remaining}')
        if i < len(todo):
            time.sleep(args.pause)
    log('done')


def lookup(server, user, line_days, today):
    """Ask the account's own server when it last posted. -> ('agrees' | 'stale' | 'unverified', date or note)"""
    url = f'https://{server}/api/v1/accounts/lookup?acct={urllib.parse.quote(user)}'
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=10) as resp:
                last = (json.load(resp).get('last_status_at') or '')[:10]
            if not last:
                return 'agrees', 'no posts'
            return ('stale', last) if (today - dt.date.fromisoformat(last)).days <= line_days else ('agrees', last)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 0:
                try:
                    wait = min(int(e.headers.get('Retry-After') or 30), 60)
                except ValueError:
                    wait = 30
                time.sleep(wait)
                continue
            return 'unverified', f'HTTP {e.code}'
        except Exception:
            return 'unverified', 'no answer'
    return 'unverified', 'rate limited'


def cmd_check(args):
    """Second opinion on every selected silent account: a post on its own server that your instance missed flips the row to keep."""
    run = args.dir
    with open(os.path.join(run, 'state.json')) as f:
        state = json.load(f)
    line = state['policy']['silent_days']
    path = os.path.join(run, 'review.csv')
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    by_server = defaultdict(list)
    for r in rows:
        if r['action'] == 'unfollow' and r['group'].startswith('B'):
            by_server[r['server']].append(r)
    today = dt.date.today()
    log(f"checking {sum(len(v) for v in by_server.values())} selected accounts on {len(by_server)} servers (one server at a time per server, {args.pace}s apart)")

    def one_server(item):
        server, rs = item
        out = []
        for i, r in enumerate(rs):
            out.append((r['id'],) + lookup(server, r['acct'].split('@', 1)[0], line, today))
            if i < len(rs) - 1:
                time.sleep(args.pace)
        return out
    with ThreadPoolExecutor(10) as ex:
        res = [x for part in ex.map(one_server, sorted(by_server.items(), key=lambda kv: -len(kv[1]))) for x in part]
    print('second opinion:', dict(Counter(v for _, v, _ in res)))
    print('could not verify:', dict(Counter(note for _, v, note in res if v == 'unverified')))
    stale = {i: last for i, v, last in res if v == 'stale'}
    for r in rows:
        if r['id'] in stale:
            r['action'], r['reason'] = 'keep', f"posted {stale[r['id']]} on its own server (your instance missed it) | " + r['reason']
    write_review(path, rows)
    state['checked'] = dt.datetime.now().isoformat(timespec='seconds')
    write_private(os.path.join(run, 'state.json'), json.dumps(state))
    print(f"flipped {len(stale)} rows to keep | selected now: {sum(r['action'] == 'unfollow' for r in rows)}")


def cmd_verify(args):
    run = args.dir
    with open(os.path.join(run, 'state.json')) as f:
        state = json.load(f)
    api = Api(INSTANCE, read_token())
    me, _ = api.request('GET', '/api/v1/accounts/verify_credentials')
    now_ids = {a['id'] for a in get_all(api, f"/api/v1/accounts/{me['id']}/following", {'limit': 80})}
    orig = set(state['following_ids'])
    rows = [json.loads(l) for l in open(os.path.join(run, 'unfollowed.jsonl'), encoding='utf-8')] if os.path.exists(os.path.join(run, 'unfollowed.jsonl')) else []
    unfollowed = {j['id'] for j in rows if j['status'] in ('unfollowed', 'gone')}
    removed, still, unexpected, added = orig - now_ids, unfollowed & now_ids, (orig - now_ids) - unfollowed, now_ids - orig
    print(f"following before: {len(orig)} | now: {len(now_ids)} (API says {me['following_count']}) | logged unfollows: {len(unfollowed)}")
    print(f'removed from the list: {len(removed)} | logged but still followed: {len(still)} | removed by something other than this run: {len(unexpected)} | newly followed since the build: {len(added)}')
    print('log statuses:', dict(Counter(j['status'] for j in rows)))
    path = os.path.join(run, 'undo-following.csv')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Account address', 'Show boosts', 'Notify on new posts', 'Languages'])
        for j in rows:
            if j['status'] == 'unfollowed':
                w.writerow([j['acct'], j['show_boosts'], j['notify'], j['languages']])
    print('undo file:', path)


def main():
    global SILENT_DAYS, PROTECT_MUTUALS
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    for name, fn in (('build', cmd_build), ('check', cmd_check), ('apply', cmd_apply), ('verify', cmd_verify)):
        s = sub.add_parser(name)
        s.add_argument('--dir', required=True)
        s.set_defaults(fn=fn)
    bp = sub.choices['build']
    bp.add_argument('--silent-days', type=int, default=SILENT_DAYS, help='live server: select accounts silent longer than this')
    bp.add_argument('--prune-mutuals', action='store_true', help='do not keep a silent account just because it follows you back')
    sub.choices['check'].add_argument('--pace', type=float, default=1.2, help='seconds between lookups on one server')
    ap = sub.choices['apply']
    ap.add_argument('--skip-check', action='store_true')
    ap.add_argument('--yes', action='store_true')
    ap.add_argument('--batch', type=int, default=25)
    ap.add_argument('--delay', type=float, default=1.5, help='seconds between calls')
    ap.add_argument('--pause', type=float, default=40, help='seconds between batches')
    ap.add_argument('--reserve', type=int, default=60, help='wait for the rate-limit window when fewer calls than this are left')
    ap.add_argument('--max', type=int, default=1500)
    args = p.parse_args()
    if args.cmd == 'build':
        SILENT_DAYS, PROTECT_MUTUALS = args.silent_days, not args.prune_mutuals
    args.fn(args)


if __name__ == '__main__':
    main()
