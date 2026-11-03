#!/usr/bin/env python3
"""Fastmail CalDAV: list calendars, list events, or create all-day/timed events.

Usage:
  python3 fm-caldav.py calendars
  python3 fm-caldav.py events <calendar-uid-path> [start YYYYMMDD] [end YYYYMMDD]
  python3 fm-caldav.py create <calendar-uid-path> <events.json>

<calendar-uid-path> is the last URL segment of the calendar collection, e.g.
  875b4b15-b807-47ee-a8c8-cfe861151d49

events.json: list of objects
  {"start":"2027-03-29","end":"2027-03-30"|null,"summary":"...","desc":"...",
   "timed":["20270329T220000Z","20270330T000000Z"]|null}

Deterministic UIDs (sha1 of start|end|summary) + If-None-Match: * make `create`
idempotent — rerunning cannot duplicate events. Prints per-event status.
"""
import base64, datetime, hashlib, json, os, re, sys, urllib.request, urllib.error

USER = os.environ['FASTMAIL_EMAIL']
AUTH = 'Basic ' + base64.b64encode(f"{USER}:{os.environ['FASTMAIL_APP_PASSWORD']}".encode()).decode()
HOME = f'https://caldav.fastmail.com/dav/calendars/user/{USER}/'


def req(method, url, body=None, depth='0', headers=None):
    h = {'Authorization': AUTH, 'Depth': depth, 'Content-Type': 'application/xml; charset=utf-8'}
    if headers:
        h.update(headers)
    r = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, resp.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')


def calendars():
    s, b = req('PROPFIND', HOME, depth='1')
    assert s == 207, f'PROPFIND {s}'
    for r in re.findall(r'<d:response>(.*?)</d:response>', b, re.S):
        href = re.search(r'<d:href>(.*?)</d:href>', r).group(1)
        m = re.search(r'<d:displayname>(.*?)</d:displayname>', r)
        name = re.sub(r'<!\[CDATA\[|\]\]>', '', m.group(1)) if m else '(none)'
        is_cal = 'c:calendar/' in r
        print(f'{href}  |  {name}  |  {"calendar" if is_cal else ""}')


def list_events(cal, start=None, end=None):
    tr = ''
    if start and end:
        tr = f'<c:time-range start="{start}T000000Z" end="{end}T000000Z"/>'
    body = (b'<?xml version="1.0"?><c:calendar-query xmlns:d="DAV:" '
            b'xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:getetag/>'
            b'<c:calendar-data/></d:prop><c:filter><c:comp-filter name="VCALENDAR">'
            f'<c:comp-filter name="VEVENT">{tr}</c:comp-filter></c:comp-filter>'
            b'</c:filter></c:calendar-query>').encode()
    url = HOME + cal.rstrip('/') + '/'
    s, b = req('REPORT', url, body, depth='1')
    assert s == 207, f'REPORT {s}: {b[:300]}'
    print('events:', b.count('BEGIN:VEVENT'))
    for m in re.finditer(r'DTSTART[^:]*:(\w+).*?SUMMARY:(.*?)\r?\n', b, re.S):
        print(m.group(1), m.group(2))


def esc(s):
    return s.replace('\\', '\\\\').replace(',', '\,').replace(';', '\;').replace('\n', '\n')


def create(cal, path):
    events = json.load(open(path))
    url = HOME + cal.rstrip('/') + '/'
    ok = fail = 0
    for ev in events:
        end = ev.get('end')
        uid = hashlib.sha1(f"{ev['start']}|{end}|{ev['summary']}".encode()).hexdigest() + '@fm-caldav.local'
        if ev.get('timed'):
            dt = f'DTSTART:{ev["timed"][0]}\r\nDTEND:{ev["timed"][1]}'
        else:
            s = datetime.date.fromisoformat(ev['start'])
            e = (datetime.date.fromisoformat(end) if end else s) + datetime.timedelta(days=1)
            dt = f'DTSTART;VALUE=DATE:{s:%Y%m%d}\r\nDTEND;VALUE=DATE:{e:%Y%m%d}'
        desc = f'\r\nDESCRIPTION:{esc(ev["desc"])}' if ev.get('desc') else ''
        stamp = datetime.datetime.now(datetime.UTC).strftime('%Y%m%dT%H%M%SZ')
        ics = ('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//fm-caldav//EN\r\n'
               f'BEGIN:VEVENT\r\nUID:{uid}\r\nDTSTAMP:{stamp}\r\n'
               f'{dt}\r\nSUMMARY:{esc(ev["summary"])}{desc}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n')
        st, _ = req('PUT', url + uid + '.ics', ics.encode(),
                    headers={'If-None-Match': '*', 'Content-Type': 'text/calendar; charset=utf-8'})
        if st in (200, 201, 204):
            ok += 1
        else:
            fail += 1
            print('FAIL', st, ev['start'], ev['summary'])
    print(f'events={len(events)} ok={ok} fail={fail}')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'calendars':
        calendars()
    elif cmd == 'events':
        list_events(sys.argv[2], *sys.argv[3:5])
    elif cmd == 'create':
        create(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
