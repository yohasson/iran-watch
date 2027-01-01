"""Iran watch – on-demand signal reader (runs on GitHub's servers, free).
Sections: X, Telegram, Truth Social, Bluesky, Iran internet (IODA), NASA fire hotspots (FIRMS),
military aircraft (adsb.lol), GPS jamming (gpsjam). Every section is independent and never fails the job.
Output: x/feed.json (full) and x/summary.json (small)."""
import json, os, re, time, csv, io, gzip, html as _html, statistics, urllib.request, urllib.parse, datetime as dt
NOW = dt.datetime.now(dt.timezone.utc)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def get(url, hdr=None, t=30, raw=False):
    r = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9', **(hdr or {})})
    with urllib.request.urlopen(r, timeout=t) as x:
        b = x.read()
        if x.headers.get('Content-Encoding') == 'gzip': b = gzip.decompress(b)
        return x.status, (b if raw else b.decode('utf-8', 'replace'))
def strip(s):
    s = re.sub(r'<br\s*/?>', '\n', s or ''); s = re.sub(r'<[^>]+>', '', s); return _html.unescape(s).strip()
def cfg(name, key):
    try: return json.load(open('x/' + name))[key]
    except Exception: return []
res = {'fetched_utc': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'sections': {}}
def section(name, fn):
    t0 = time.time()
    try: out = fn()
    except Exception as ex: out = {'status': 'error: %s' % str(ex)[:200]}
    out['seconds'] = round(time.time() - t0, 1); res['sections'][name] = out
    print(name, out.get('status'), out.get('ok', ''))

# ---------- X ----------
def x_section():
    acc = cfg('accounts.json', 'accounts'); tok = os.environ.get('X_BEARER_TOKEN', '').strip(); rows = []
    def synd(h):
        for host in ('https://syndication.twitter.com', 'https://syndication.x.com'):
            for attempt in range(2):
                try:
                    st, page = get(host + '/srv/timeline-profile/screen-name/' + urllib.parse.quote(h) + '?showReplies=false')
                except urllib.error.HTTPError as e:
                    if e.code == 429 and attempt == 0: time.sleep(45); continue
                    raise
                m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', page, re.S)
                if not m: break
                ents = (((json.loads(m.group(1)).get('props') or {}).get('pageProps') or {}).get('timeline') or {}).get('entries') or []
                return [{'created_at': (e['content']['tweet'].get('created_at')), 'text': e['content']['tweet'].get('full_text') or e['content']['tweet'].get('text'),
                         'url': 'https://x.com/%s/status/%s' % (h, e['content']['tweet'].get('id_str'))} for e in ents if (e.get('content') or {}).get('tweet')]
        return None
    def api(h):
        H = {'Authorization': 'Bearer ' + tok}
        uid = json.loads(get('https://api.twitter.com/2/users/by/username/' + h, H)[1])['data']['id']
        d = json.loads(get('https://api.twitter.com/2/users/%s/tweets?max_results=10&tweet.fields=created_at' % uid, H)[1])
        return [{'created_at': t.get('created_at'), 'text': t['text'], 'url': 'https://x.com/%s/status/%s' % (h, t['id'])} for t in d.get('data', [])]
    blocked = 0
    for a in acc:
        rec = {'handle': a['handle'], 'who': a.get('who'), 'tier': a.get('tier')}
        try:
            p = api(a['handle']) if tok else (None if blocked >= 3 else synd(a['handle']))
            rec['status'] = 'ok' if p else ('skipped (X blocking this server)' if blocked >= 3 else 'no posts')
            if p: rec['posts'] = p[:10]
        except Exception as ex:
            rec['status'] = 'error: %s' % str(ex)[:120]
            if '429' in str(ex) or '403' in str(ex): blocked += 1
        rows.append(rec); time.sleep(6)
    ok = sum(1 for r in rows if r.get('posts'))
    return {'status': ('api' if tok else 'free embed feed') + (' – blocked by X' if blocked >= 3 and not ok else ''), 'ok': '%d/%d' % (ok, len(rows)), 'accounts': rows}

# ---------- Telegram ----------
def tg_section():
    rows = []
    for c in cfg('telegram.json', 'channels'):
        rec = {'channel': c['name'], 'who': c.get('who'), 'tier': c.get('tier')}
        for n in [c['name']] + c.get('alt', []):
            try:
                st, page = get('https://t.me/s/' + urllib.parse.quote(n))
            except Exception as ex:
                rec.update(used=n, status='error: %s' % str(ex)[:100]); continue
            if 'tgme_widget_message' not in page:
                rec.update(used=n, status='no public preview'); continue
            posts = []
            for blk in re.split(r'<div class="tgme_widget_message_wrap', page)[1:]:
                pid = re.search(r'data-post="([^"]+)"', blk); tm = re.search(r'<time[^>]*datetime="([^"]+)"', blk)
                tx = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blk, re.S)
                if pid: posts.append({'created_at': tm.group(1) if tm else None, 'text': strip(tx.group(1))[:1200] if tx else '[media only]', 'url': 'https://t.me/' + pid.group(1)})
            posts.reverse(); rec.update(used=n, status='ok' if posts else 'no posts')
            if posts: rec['posts'] = posts[:15]; break
        rows.append(rec); time.sleep(1)
    return {'status': 'ok', 'ok': '%d/%d' % (sum(1 for r in rows if r.get('posts')), len(rows)), 'channels': rows}

# ---------- Truth Social (Trump) ----------
def truth_section():
    try:
        st, b = get('https://truthsocial.com/api/v1/accounts/107780257626128497/statuses?exclude_replies=true&limit=20', {'Accept': 'application/json'})
        d = json.loads(b)
        posts = [{'created_at': p['created_at'], 'text': strip(p.get('content'))[:1500], 'url': p.get('url')} for p in d]
        return {'status': 'ok (truthsocial.com)', 'posts': posts}
    except Exception as ex:
        first = str(ex)[:100]
    st, b = get('https://trumpstruth.org/feed')      # free public archive of Trump's Truth Social posts (RSS)
    items = re.findall(r'<item>(.*?)</item>', b, re.S)[:20]
    posts = [{'created_at': (re.search(r'<pubDate>(.*?)</pubDate>', i) or [None, None])[1], 'text': strip((re.search(r'<description>(.*?)</description>', i, re.S) or [None, ''])[1].replace('<![CDATA[', '').replace(']]>', ''))[:1500],
              'url': (re.search(r'<link>(.*?)</link>', i) or [None, None])[1]} for i in items]
    return {'status': 'ok (trumpstruth.org archive; direct site said: %s)' % first, 'posts': posts}

# ---------- Bluesky ----------
def bsky_section():
    rows = []
    for h in cfg('bluesky.json', 'accounts'):
        try:
            d = json.loads(get('https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?filter=posts_no_replies&limit=15&actor=' + urllib.parse.quote(h['handle']))[1])
            posts = [{'created_at': f['post']['record'].get('createdAt'), 'text': f['post']['record'].get('text', '')[:1200],
                      'url': 'https://bsky.app/profile/%s/post/%s' % (h['handle'], f['post']['uri'].rsplit('/', 1)[-1])} for f in d.get('feed', [])]
            rows.append({'handle': h['handle'], 'who': h.get('who'), 'tier': h.get('tier'), 'status': 'ok' if posts else 'no posts', 'posts': posts})
        except Exception as ex:
            rows.append({'handle': h['handle'], 'who': h.get('who'), 'status': 'error: %s' % str(ex)[:100]})
        time.sleep(0.5)
    return {'status': 'ok', 'ok': '%d/%d' % (sum(1 for r in rows if r.get('posts')), len(rows)), 'accounts': rows}

# ---------- Iran internet (IODA) ----------
def ioda_section():
    until = int(NOW.timestamp()); frm = until - 3 * 86400
    d = json.loads(get('https://api.ioda.inetintel.cc.gatech.edu/v2/signals/raw/country/IR?from=%d&until=%d' % (frm, until))[1])
    out = {}
    for grp in d.get('data', []):
        for s in (grp if isinstance(grp, list) else [grp]):
            v = [x for x in (s.get('values') or []) if isinstance(x, (int, float))]
            if len(v) < 10: continue
            base = statistics.median(v[:-6]) if len(v) > 12 else statistics.median(v)
            last = statistics.mean(v[-3:])
            out[s.get('datasource')] = {'last': round(last, 1), 'median_3d': round(base, 1), 'ratio': round(last / base, 3) if base else None}
    drop = [k for k, x in out.items() if x['ratio'] is not None and x['ratio'] < 0.8]
    return {'status': 'ok', 'signals': out, 'alert': ('possible national outage: ' + ', '.join(drop)) if drop else 'normal'}

# ---------- NASA fire hotspots (FIRMS, public 24h files, no key) ----------
SITES = {'Bandar Abbas': (27.18, 56.27), 'Qeshm': (26.75, 55.9), 'Isfahan': (32.65, 51.67), 'Natanz': (33.72, 51.73), 'Fordow': (34.88, 50.99),
         'Bushehr': (28.92, 50.84), 'Tehran': (35.69, 51.39), 'Tabriz': (38.08, 46.29), 'Kermanshah': (34.31, 47.07), 'Shiraz': (29.59, 52.58), 'Chabahar': (25.29, 60.64), 'Jask': (25.64, 57.77)}
def firms_section():
    pts = []
    for f in ('noaa-20-viirs-c2/csv/J1_VIIRS_C2_Global_24h.csv', 'suomi-npp-viirs-c2/csv/SUOMI_VIIRS_C2_Global_24h.csv'):
        try:
            st, b = get('https://firms.modaps.eosdis.nasa.gov/data/active_fire/' + f, t=90)
        except Exception as ex:
            continue
        for r in csv.DictReader(io.StringIO(b)):
            la, lo_ = float(r['latitude']), float(r['longitude'])
            if 25 <= la <= 39.8 and 44 <= lo_ <= 63.3:
                pts.append({'lat': la, 'lon': lo_, 'frp': float(r.get('frp') or 0), 'date': r.get('acq_date'), 'time': r.get('acq_time'), 'sat': f.split('/')[0]})
    near = {}
    for p in pts:
        for n, (la, lo_) in SITES.items():
            if abs(p['lat'] - la) < 0.35 and abs(p['lon'] - lo_) < 0.35: near.setdefault(n, []).append(p)
    top = sorted(pts, key=lambda p: -p['frp'])[:15]
    return {'status': 'ok' if pts else 'no data', 'iran_hotspots_24h': len(pts),
            'near_sites': {k: {'count': len(v), 'max_frp': max(x['frp'] for x in v)} for k, v in near.items()}, 'top_frp': top,
            'note': 'Khuzestan/Bushehr oil and gas flares are permanent; compare with earlier runs before reading anything into counts.'}

# ---------- Military aircraft (adsb.lol, free) ----------
WATCH = {'K35R': 'KC-135 tanker', 'KC46': 'KC-46 tanker', 'K35E': 'KC-135 tanker', 'KC10': 'KC-10 tanker', 'E3TF': 'E-3 AWACS', 'E3CF': 'E-3 AWACS', 'E7WW': 'E-7 AEW',
         'R135': 'RC-135 recon', 'B52': 'B-52 bomber', 'B1': 'B-1 bomber', 'B2': 'B-2 bomber', 'C17': 'C-17 airlift', 'C5M': 'C-5 airlift', 'P8': 'P-8 patrol', 'Q4': 'RQ-4 drone', 'MQ9': 'MQ-9 drone', 'E6': 'E-6 TACAMO'}
def adsb_section():
    d = json.loads(get('https://api.adsb.lol/v2/mil')[1]); ac = d.get('ac', [])
    def inreg(a, box): la, lo_ = a.get('lat'), a.get('lon'); return la is not None and box[0] <= la <= box[1] and box[2] <= lo_ <= box[3]
    ME = (12, 42, 25, 65); EU = (35, 60, -10, 30)
    me = [a for a in ac if inreg(a, ME)]; eu = [a for a in ac if inreg(a, EU)]
    def tally(lst):
        t = {}
        for a in lst:
            k = WATCH.get(a.get('t'))
            if k: t[k] = t.get(k, 0) + 1
        return t
    return {'status': 'ok', 'total_mil_tracked': len(ac), 'middle_east': tally(me), 'europe_med': tally(eu),
            'middle_east_list': [{'type': a.get('t'), 'call': (a.get('flight') or '').strip(), 'lat': a.get('lat'), 'lon': a.get('lon'), 'alt': a.get('alt_baro')} for a in me if a.get('t') in WATCH][:60],
            'note': 'Only aircraft broadcasting ADS-B are seen; many military flights switch it off.'}

# ---------- GPS jamming (gpsjam.org daily data) ----------
def gpsjam_section():
    import h3
    REG = {'Iran': (25, 39.8, 44, 63.3), 'Gulf': (23, 30, 47, 57), 'Israel': (29.4, 33.4, 34.2, 35.9), 'Iraq': (29, 37.4, 38.8, 48.6)}
    for back in (1, 2):
        day = (NOW - dt.timedelta(days=back)).strftime('%Y-%m-%d')
        try: st, b = get('https://gpsjam.org/data/%s-h3_4.csv' % day, t=60); break
        except Exception: b = None
    if not b: return {'status': 'no data'}
    agg = {k: [0, 0] for k in REG}
    for r in csv.DictReader(io.StringIO(b)):
        try:
            la, lo_ = (h3.cell_to_latlng(r['hex']) if hasattr(h3, 'cell_to_latlng') else h3.h3_to_geo(r['hex']))
            good, bad = int(r['count_good_aircraft']), int(r['count_bad_aircraft'])
        except Exception: continue
        for k, (a, b2, c, d) in REG.items():
            if a <= la <= b2 and c <= lo_ <= d: agg[k][0] += good; agg[k][1] += bad
    return {'status': 'ok', 'day': day, 'bad_share_pct': {k: round(100 * v[1] / max(1, v[0] + v[1]), 1) for k, v in agg.items()}, 'aircraft': {k: sum(v) for k, v in agg.items()}}

for name, fn in (('telegram', tg_section), ('truth_social', truth_section), ('bluesky', bsky_section), ('iran_internet', ioda_section),
                 ('fire_hotspots', firms_section), ('military_aircraft', adsb_section), ('gps_jamming', gpsjam_section), ('x', x_section)):
    section(name, fn)
os.makedirs('x', exist_ok=True)
json.dump(res, open('x/feed.json', 'w'), ensure_ascii=False)
summ = {'fetched_utc': res['fetched_utc'], 'status': {k: {kk: v.get(kk) for kk in ('status', 'ok', 'alert', 'iran_hotspots_24h', 'near_sites', 'middle_east', 'bad_share_pct', 'signals') if v.get(kk) is not None} for k, v in res['sections'].items()}}
json.dump(summ, open('x/summary.json', 'w'), ensure_ascii=False, indent=1)
