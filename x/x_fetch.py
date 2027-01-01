"""Read recent posts straight from X for a list of accounts.
Route 1 (default, no key): X's public embed/syndication timeline (the same feed embedded X timelines use).
Route 2 (if repo secret X_BEARER_TOKEN is set): official X API v2.
Writes x/feed.json. Never fails the job."""
import json, os, re, sys, time, urllib.request, urllib.parse, datetime
ACC = json.load(open('x/accounts.json'))['accounts']
TOK = os.environ.get('X_BEARER_TOKEN', '').strip()
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def get(url, hdr=None, t=25):
    r = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9', **(hdr or {})})
    with urllib.request.urlopen(r, timeout=t) as x:
        return x.status, x.read().decode('utf-8', 'replace')
def via_syndication(h):
    st, html = get('https://syndication.twitter.com/srv/timeline-profile/screen-name/' + urllib.parse.quote(h))
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if not m: return None, 'no data block (HTTP %s, %d bytes)' % (st, len(html))
    d = json.loads(m.group(1))
    ents = (((d.get('props') or {}).get('pageProps') or {}).get('timeline') or {}).get('entries') or []
    out = []
    for e in ents:
        tw = ((e.get('content') or {}).get('tweet')) or {}
        if not tw: continue
        u = tw.get('user') or {}
        out.append({'id': tw.get('id_str'), 'created_at': tw.get('created_at'), 'text': tw.get('full_text') or tw.get('text'),
                    'author': u.get('screen_name'), 'url': 'https://x.com/%s/status/%s' % (u.get('screen_name') or h, tw.get('id_str')),
                    'retweet': bool(tw.get('retweeted_status')), 'likes': tw.get('favorite_count'), 'reposts': tw.get('retweet_count')})
    return out, 'ok' if out else 'no posts in feed'
def via_api(h):
    H = {'Authorization': 'Bearer ' + TOK}
    st, b = get('https://api.twitter.com/2/users/by/username/' + h, H)
    uid = json.loads(b)['data']['id']
    st, b = get('https://api.twitter.com/2/users/%s/tweets?max_results=20&tweet.fields=created_at,public_metrics' % uid, H)
    out = [{'id': t['id'], 'created_at': t.get('created_at'), 'text': t.get('text'), 'author': h, 'url': 'https://x.com/%s/status/%s' % (h, t['id']),
            'likes': (t.get('public_metrics') or {}).get('like_count'), 'reposts': (t.get('public_metrics') or {}).get('retweet_count')} for t in json.loads(b).get('data', [])]
    return out, 'ok (api)' if out else 'no posts (api)'
res = {'fetched_utc': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'route': 'api' if TOK else 'syndication', 'accounts': []}
for a in ACC:
    rec = {'handle': a['handle'], 'who': a.get('who'), 'tier': a.get('tier')}
    for h in [a['handle']] + a.get('alt', []):
        try:
            posts, note = (via_api if TOK else via_syndication)(h)
        except Exception as ex:
            posts, note = None, 'error: %s' % str(ex)[:160]
        rec.update(used=h, status=note)
        if posts:
            rec['posts'] = posts[:15]; break
        time.sleep(1.5)
    res['accounts'].append(rec)
    time.sleep(1.5)
res['ok_accounts'] = sum(1 for r in res['accounts'] if r.get('posts'))
os.makedirs('x', exist_ok=True)
json.dump(res, open('x/feed.json', 'w'), ensure_ascii=False, indent=0)
print('accounts with posts:', res['ok_accounts'], 'of', len(ACC))

# ---------------- Telegram (public channel preview pages t.me/s/<name>, no login) ----------------
import html as _html
def _strip(s):
    s = re.sub(r'<br\s*/?>', '\n', s); s = re.sub(r'<[^>]+>', '', s)
    return _html.unescape(s).strip()
def tg_read(name):
    st, page = get('https://t.me/s/' + urllib.parse.quote(name))
    if 'tgme_widget_message' not in page:
        return None, 'no public preview (HTTP %s)' % st
    out = []
    for blk in re.split(r'<div class="tgme_widget_message_wrap', page)[1:]:
        pid = re.search(r'data-post="([^"]+)"', blk)
        tm = re.search(r'<time[^>]*datetime="([^"]+)"', blk)
        tx = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blk, re.S)
        vw = re.search(r'<span class="tgme_widget_message_views">([^<]+)</span>', blk)
        fw = 'tgme_widget_message_forwarded_from' in blk
        if not pid: continue
        out.append({'id': pid.group(1), 'created_at': tm.group(1) if tm else None,
                    'text': _strip(tx.group(1))[:1500] if tx else '[media only]',
                    'views': vw.group(1) if vw else None, 'forwarded': fw, 'url': 'https://t.me/' + pid.group(1)})
    out.reverse()
    return out, 'ok' if out else 'no posts'
try:
    CH = json.load(open('x/telegram.json'))['channels']
except Exception:
    CH = []
res['telegram'] = []
for c in CH:
    rec = {'channel': c['name'], 'who': c.get('who'), 'tier': c.get('tier')}
    for n in [c['name']] + c.get('alt', []):
        try:
            posts, note = tg_read(n)
        except Exception as ex:
            posts, note = None, 'error: %s' % str(ex)[:160]
        rec.update(used=n, status=note)
        if posts:
            rec['posts'] = posts[:20]; break
        time.sleep(1)
    res['telegram'].append(rec); time.sleep(1)
res['ok_channels'] = sum(1 for r in res['telegram'] if r.get('posts'))
json.dump(res, open('x/feed.json', 'w'), ensure_ascii=False, indent=0)
print('telegram channels with posts:', res['ok_channels'], 'of', len(CH))
