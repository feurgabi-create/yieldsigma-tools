"""Yield Sigma(TM) weekly sigma report (Stardust Capital Labs, Dec 2026).
Builds weekly.html (the latest issue) and weekly/YYYY-MM-DD.html (the archive copy) for tools.yieldsigma.com
from the Gist: stocks.csv (sigma, the workbook's 30-day sigma move, yields, prices, 52-week low) and prices.csv
(daily closes, for the 52-week high). Sectors from sectors.js, funds left out (funds.js), names from profiles.json.
Run every Saturday by .github/workflows/weekly.yml; no human input.

Hard stops (the last published issue stays up, nothing is written):
  - a Gist file can't be read, or the stocks.csv header isn't the expected one
  - fewer than 150 stocks with a sigma and a 30-day move
Left out of the statistics, and listed in the data notes: names with no sigma or no 30-day move, names with an
implausible 10-year average yield or standard deviation, names with no sector, funds.
If prices.csv is more than 7 days behind, the 52-week high figures are left out (noted on the page)."""
import csv, io, json, math, os, re, statistics as st, sys, urllib.request, datetime as dt, html

GIST = 'https://gist.githubusercontent.com/feurgabi-create/94abe3b6de993ea6a6e888053b242b82/raw/'
LOCAL = os.environ.get('YS_LOCAL')  # folder with stocks.csv / prices.csv for a local test run
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date()
if os.environ.get('YS_DATE'): TODAY = dt.date.fromisoformat(os.environ['YS_DATE'])

def get(name):
    if LOCAL: return open(os.path.join(LOCAL, name), encoding='utf-8').read()
    return urllib.request.urlopen(GIST + name + '?x=' + str(int(dt.datetime.now().timestamp())), timeout=90).read().decode('utf-8')

def stop(msg):
    print('STOP: ' + msg + ' (last issue left as is)'); sys.exit(0)

try:
    S_TXT, P_TXT = get('stocks.csv'), get('prices.csv')
except Exception as e:
    stop('Gist not readable: %s' % e)

# ---------- reference lists
src = open('sectors.js', encoding='utf-8').read()
groups = json.loads(re.search(r'groups:(\[.*?\]\])', src, re.S).group(1))
SHORT = {'Consumer Staples': 'Staples', 'Consumer Discretionary': 'Discretionary', 'Communication Services': 'Communication'}
SECTOR = {}
for g in groups:
    for t in g[2].split():
        SECTOR[t.replace('_', ' ')] = SHORT.get(g[0], g[0])
FUNDS = set(re.search(r"var L='([^']*)'", open('funds.js', encoding='utf-8').read()).group(1).split())
PROF = json.load(open('profiles.json', encoding='utf-8'))
TAIL = re.compile(r'[\s,]+(inc\.?|incorporated|corp\.?|corporation|company|co\.?|plc|p\.l\.c\.|ltd\.?|limited|llc|l\.?p\.?|n\.v\.|s\.a\.|&|and)$', re.I)
def clean(n):
    n = re.sub(r'\s+', ' ', n or '').strip(); n = re.sub(r'^the\s+', '', n, flags=re.I)
    while True:
        m = TAIL.sub('', n).strip()
        if m == n or not m: return n
        n = m
def name_for(t, raw):
    p = PROF.get(t) or PROF.get(re.sub(r'[\s./]+', '-', t))
    if isinstance(p, dict) and p.get('name'): return clean(p['name'])
    n = re.sub(r'\s*\(.*$', '', raw or t).strip()
    return clean(n.title()) or t

# ---------- stocks.csv
rows = list(csv.reader(io.StringIO(S_TXT)))
if len(rows) < 2 or len(rows[0]) < 11 or 'ticker' not in rows[0][9].lower():
    stop('stocks.csv header not recognized')
def num(x):
    x = (x or '').strip().replace('$', '').replace(',', '').replace('%', '').replace('−', '-')
    try:
        v = float(x); return v if math.isfinite(v) else None
    except ValueError: return None
def direction(raw):
    raw = raw or ''
    up = re.search('[⇧⇡⇑⬆↑▲▴↗]', raw); dn = re.search('[⇩⇣⇓⬇↓▼▾↘]', raw)
    m = re.search(r'[-+]?\d*\.?\d+', raw)
    if not m: return None
    v = abs(float(m.group(0)))
    if up: return v
    if dn: return -v
    return float(m.group(0))
ALL, missing, implausible, nosector = [], [], [], []
for c in rows[1:]:
    if len(c) < 11: continue
    t = c[9].strip().upper()
    if not t or t in FUNDS or t == 'TNX': continue   # TNX: the 10-year Treasury row, not a stock
    sec = SECTOR.get(t)
    sig, tr, avg, sd = num(c[8]), direction(c[10]), num(c[5]), num(c[6])
    if sec is None: nosector.append(t); continue
    if sig is None or tr is None: missing.append(t); continue
    if avg is None or avg < 0.2 or sd is None or sd <= 0.01 or abs(sig) > 6: implausible.append(t); continue
    ALL.append(dict(t=t, n=name_for(t, c[0]), s=sec, now=sig, tr=tr, then=round(sig - tr, 2), y=num(c[4]), avg=avg,
                    px=num(c[1]), lo=num(c[2]), div=num(c[3])))
if len(ALL) < 150: stop('only %d stocks with a sigma and a 30-day move' % len(ALL))

# ---------- history.csv: dividend yield 6 months ago (Dec 20, 2026)
# Rebuilt as the yearly dividend amount over the stock price at the end of the month 6 months back (the same way
# the Macro card rebuilds past yields). If the file can't be read, the dividend yield point leaves out the 6-month part.
Y6, Y6_LABEL = {}, None
try:
    HL = get('history.csv').split('\n'); HH = HL[0].rstrip('\r').split('\t')
    iT, iF, iP, iD = HH.index('ticker'), HH.index('first'), HH.index('p'), HH.index('d')
    m6 = TODAY.year * 12 + TODAY.month - 1 - 6
    Y6_LABEL = '%s %d' % (dt.date(m6 // 12, m6 % 12 + 1, 1).strftime('%b'), m6 // 12)
    for line in HL[1:]:
        f_ = line.rstrip('\r').split('\t')
        if len(f_) <= iD or not f_[iT]: continue
        st0 = int(f_[iF][:4]) * 12 + int(f_[iF][5:7]) - 1
        p_ = f_[iP].split(','); i6 = m6 - st0
        if i6 < 0 or i6 >= len(p_): continue
        pv = num(p_[i6]); dy = {}
        for kv in f_[iD].split(','):
            k_ = kv.split(':')
            if len(k_) == 2 and num(k_[1]) is not None: dy[int(k_[0])] = num(k_[1])
        dv = dy.get(m6 // 12) or dy.get(m6 // 12 - 1)
        if pv and pv > 0 and dv and dv > 0 and dv / pv * 100 < 25: Y6[f_[iT].strip().upper()] = dv / pv * 100
except Exception:
    Y6 = {}

# ---------- prices.csv: 52-week high
hi_ok, px_last = False, None
try:
    pl = list(csv.reader(io.StringIO(P_TXT)))
    dates = pl[0][1:]; px_last = dt.date.fromisoformat(dates[-1])
    if (TODAY - px_last).days <= 7:
        hi_ok = True
        idx = max(0, len(dates) - 252)
        HI = {}
        for r in pl[1:]:
            vals = [num(v) for v in r[1 + idx:]]
            vals = [v for v in vals if v and v > 0]
            if vals: HI[r[0].strip().upper()] = max(vals)
        for o in ALL:
            h = HI.get(o['t'])
            o['hi'] = max(h, o['px']) if h and o['px'] else None
except Exception:
    hi_ok = False
if not hi_ok:
    for o in ALL: o['hi'] = None

# ---------- statistics
def med(a):
    a = [x for x in a if x is not None]
    return st.median(a) if a else None
def stats(G):
    s = dict(n=len(G), medTr=med([o['tr'] for o in G]), up=sum(o['tr'] > 0 for o in G), dn=sum(o['tr'] < 0 for o in G),
             medThen=med([o['then'] for o in G]), medNow=med([o['now'] for o in G]),
             nUnder=sum(o['now'] > 1 for o in G), nOver=sum(o['now'] < -1 for o in G),
             under0=sum(o['then'] > 1 for o in G), over0=sum(o['then'] < -1 for o in G))
    s['offHi'] = med([(o['px'] / o['hi'] - 1) * 100 for o in G if o['hi'] and o['px']]) if hi_ok else None
    cr = lambda f: [o['t'] for o in sorted(G, key=lambda o: -abs(o['tr'])) if f(o)]
    s['intoUnder'] = cr(lambda o: o['now'] > 1 and o['then'] <= 1); s['leftUnder'] = cr(lambda o: o['now'] <= 1 and o['then'] > 1)
    s['intoOver'] = cr(lambda o: o['now'] < -1 and o['then'] >= -1); s['leftOver'] = cr(lambda o: o['now'] >= -1 and o['then'] < -1)
    s['belowZero'] = cr(lambda o: o['now'] < 0 and o['then'] >= 0); s['aboveZero'] = cr(lambda o: o['now'] >= 0 and o['then'] < 0)
    return s
A = stats(ALL)
SECS = {}
for o in ALL: SECS.setdefault(o['s'], []).append(o)
S = {k: stats(v) for k, v in SECS.items()}
ORDER = sorted(S, key=lambda k: -S[k]['medTr'])

# ---------- formatting
E = html.escape
def sg(x): return ('+' if x > 0.004 else ('−' if x < -0.004 else '±')) + '%.2fσ' % abs(x)
def mv(x): return ('↑ ' if x > 0 else ('↓ ' if x < 0 else '')) + '%.2f' % abs(x)
def pc(x): return '–' if x is None else '%.2f%%' % x
def mo(x): return '–' if x is None else '$%s' % format(x, ',.2f')
def tl(l, k=None):
    l = l if k is None else l[:k]
    return ', '.join('<a href="card.html?ticker=%s">%s</a>' % (E(t), E(t)) for t in l) if l else '–'
def zone(x):
    if x > 1: return 'in the undervalued zone'
    if x < -1: return 'in the overvalued zone'
    return 'still in the normal range'
DATE_LONG = '%s %d, %d' % (TODAY.strftime('%b'), TODAY.day, TODAY.year)

# ---------- what stands out (fixed rules, this week's numbers)
lead = ORDER[0]; L = S[lead]
pts = []
pts.append('<b>%s:</b> %d of %d stocks saw their σ %s; median move %s. The median stock went from %s to %s: dividend yields %s, stock prices conversely %s against their dividends.%s' % (
    'A list-wide move higher' if A['medTr'] > 0 else 'A list-wide move lower', A['up'] if A['medTr'] > 0 else A['dn'], A['n'],
    'rise' if A['medTr'] > 0 else 'fall', mv(A['medTr']), sg(A['medThen']), sg(A['medNow']),
    'up' if A['medTr'] > 0 else 'down', 'lower' if A['medTr'] > 0 else 'higher',
    (' The median stock sits %.0f%% below its 52-week high.' % abs(A['offHi'])) if A['offHi'] is not None and A['offHi'] < 0 else ''))
# dividend yield point: list average now vs its 10-year average, and vs 6 months ago (same names)
YL = [o for o in ALL if o['y'] is not None and 0 < o['y'] < 25 and o['avg'] is not None]
if len(YL) >= 150:
    yN = sum(o['y'] for o in YL) / len(YL); yA = sum(o['avg'] for o in YL) / len(YL); yd = (yN / yA - 1) * 100
    tY = '<b>Dividend yield:</b> the list averages %.2f%% across %d stocks, against a 10-year average yield of %.2f%%: %.1f%% %s income per dollar invested than the 10-year norm.' % (
        yN, len(YL), yA, abs(yd), 'more' if yd >= 0 else 'less')
    Y6L = [o for o in YL if o['t'] in Y6]
    if len(Y6L) >= 150:
        y0 = sum(Y6[o['t']] for o in Y6L) / len(Y6L); y1 = sum(o['y'] for o in Y6L) / len(Y6L); d6 = (y1 / y0 - 1) * 100
        tY += ' Six months ago, at the end of %s, the same %d names averaged %.2f%%: dividend yields %s %.1f%% since, stock prices conversely %s against their dividends.' % (
            Y6_LABEL, len(Y6L), y0, 'up' if d6 >= 0 else 'down', abs(d6), 'lower' if d6 >= 0 else 'higher')
    pts.append(tY)
t2 = '<b>%s led:</b> median move %s, %d of %d %s.' % (lead, mv(L['medTr']), L['up'] if L['medTr'] > 0 else L['dn'], L['n'], 'higher' if L['medTr'] > 0 else 'lower')
if L['intoUnder']: t2 += ' %d crossed into undervalued (%s%s).' % (len(L['intoUnder']), tl(L['intoUnder'], 6), ', …' if len(L['intoUnder']) > 6 else '')
if L['leftOver']: t2 += ' %d left overvalued (%s%s).' % (len(L['leftOver']), tl(L['leftOver'], 4), ', …' if len(L['leftOver']) > 4 else '')
t2 += ' As a group they sit at %s, %s.' % (sg(L['medNow']), zone(L['medNow']))
pts.append(t2)
cheap = max(S, key=lambda k: S[k]['medNow'])
if cheap != lead:
    pts.append('<b>%s is the most undervalued sector by median</b> (%s), %d of %d names above +1σ.' % (cheap, sg(S[cheap]['medNow']), S[cheap]['nUnder'], S[cheap]['n']))
flat = sorted((k for k in S if S[k]['n'] >= 5), key=lambda k: abs(S[k]['medTr']))[:2]
pts.append('<b>Flattest:</b> ' + ' and '.join('%s (%s)' % (k, mv(S[k]['medTr'])) for k in flat) + '.')
neg = [k for k in ORDER if S[k]['medNow'] < 0]
t5 = '<b>Zone crossings:</b> %d into undervalued, %d left it; %d into overvalued, %d left it. %d slid below 0σ, %d rose above it.' % (
    len(A['intoUnder']), len(A['leftUnder']), len(A['intoOver']), len(A['leftOver']), len(A['belowZero']), len(A['aboveZero']))
if neg: t5 += ' ' + (' and '.join('%s (%s)' % (k, sg(S[k]['medNow'])) for k in neg)) + (' is the only sector' if len(neg) == 1 else ' are the only sectors') + ' with a negative median.'
pts.append(t5)

# ---------- charts (inline SVG, same look as the draft Gabe approved)
JADE, GRAY, INK, MUT, RULE, RED = '#1f7a52', '#8f9a93', '#132419', '#5d6b62', '#d9e0db', '#b3412f'
def hist_svg():
    def h(k):
        c = [0] * 13
        for o in ALL:
            v = max(-3.249, min(3.249, o[k])); c[int((v + 3.25) // 0.5)] += 1
        return c
    H0, H1 = h('then'), h('now'); W, Hh, pl_, pb, pt_ = 760, 300, 40, 40, 20
    bw = (W - pl_ - 20) / 13; ymax = max(H0 + H1) + 5
    Y = lambda v: pt_ + (Hh - pt_ - pb) * (1 - v / ymax); xo = lambda sgv: pl_ + (sgv + 3.25) / 0.5 * bw
    s = '<svg viewBox="0 0 %d %d" class=ch role=img aria-label="Distribution of sigma, now and 30 days ago">' % (W, Hh)
    s += '<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" opacity=".06"/>' % (xo(1), pt_, xo(3.25) - xo(1), Hh - pt_ - pb, JADE)
    s += '<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" opacity=".05"/>' % (xo(-3.25), pt_, xo(-1) - xo(-3.25), Hh - pt_ - pb, RED)
    step = 10 if ymax <= 60 else 20
    for g in range(0, ymax, step):
        s += '<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s"/><text x="%d" y="%.1f" class=ax text-anchor=end>%d</text>' % (pl_, W - 20, Y(g), Y(g), RULE, pl_ - 6, Y(g) + 4, g)
    for i in range(13):
        lo = -3.25 + 0.5 * i; x = pl_ + i * bw
        s += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="%s"><title>%+.2fσ to %+.2fσ: %d names now, %d 30 days ago</title></rect>' % (x + 3, Y(H1[i]), bw - 6, Y(0) - Y(H1[i]), JADE, lo, lo + .5, H1[i], H0[i])
    s += '<polyline points="%s" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="5 4"/>' % (' '.join('%.1f,%.1f' % (pl_ + i * bw + bw / 2, Y(H0[i])) for i in range(13)), GRAY)
    for i in range(13):
        s += '<circle cx="%.1f" cy="%.1f" r="4" fill="#fff" stroke="%s" stroke-width="2"><title>30 days ago: %d names</title></circle>' % (pl_ + i * bw + bw / 2, Y(H0[i]), GRAY, H0[i])
    for g in range(-3, 4):
        s += '<text x="%.1f" y="%d" class=ax text-anchor=middle>%s</text>' % (xo(g), Hh - pb + 18, sg(g).replace('.00', ''))
    s += '<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" opacity=".35"/>' % (xo(0), xo(0), pt_, Hh - pb, INK)
    s += '<text x="%.1f" y="%d" class=zl text-anchor=middle fill="%s">Undervalued</text><text x="%.1f" y="%d" class=zl text-anchor=middle fill="%s">Overvalued</text></svg>' % (xo(2.1), pt_ + 14, JADE, xo(-2.1), pt_ + 14, RED)
    return s
def dumb(rows, lo=-3, hi=3, lw=150):
    W, rh, pt_ = 760, 26, 26; H = pt_ + rh * len(rows) + 30; x0, x1 = lw, W - 60
    X = lambda v: x0 + (max(lo, min(hi, v)) - lo) / (hi - lo) * (x1 - x0)
    s = '<svg viewBox="0 0 %d %d" class=ch role=img>' % (W, H)
    s += '<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" opacity=".06"/>' % (X(1), pt_ - 8, X(hi) - X(1), rh * len(rows) + 8, JADE)
    s += '<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" opacity=".05"/>' % (X(lo), pt_ - 8, X(-1) - X(lo), rh * len(rows) + 8, RED)
    for g in range(lo, hi + 1):
        s += '<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" opacity="%s"/><text x="%.1f" y="%d" class=ax text-anchor=middle>%s</text>' % (
            X(g), X(g), pt_ - 8, pt_ + rh * len(rows), INK if g == 0 else RULE, '.35' if g == 0 else '1', X(g), pt_ + rh * len(rows) + 18, sg(g).replace('.00', ''))
    for i, (lab, a, b, tip, href) in enumerate(rows):
        y = pt_ + rh * i + rh / 2 - 4; c = JADE if b >= a else RED
        lab_s = ('<a href="%s"><text x="%d" y="%.1f" class="lb lk" text-anchor=end>%s</text></a>' % (href, x0 - 12, y + 4, E(lab))) if href else '<text x="%d" y="%.1f" class=lb text-anchor=end>%s</text>' % (x0 - 12, y + 4, E(lab))
        s += '<g class=rw><title>%s</title><rect x="0" y="%.1f" width="%d" height="%d" fill="transparent"/>%s' % (E(tip), y - rh / 2, W, rh, lab_s)
        s += '<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="2" opacity=".55"/>' % (X(a), X(b), y, y, c)
        s += '<circle cx="%.1f" cy="%.1f" r="5" fill="#fff" stroke="%s" stroke-width="2"/><circle cx="%.1f" cy="%.1f" r="6" fill="%s" stroke="#fff" stroke-width="2"/>' % (X(a), y, GRAY, X(b), y, c)
        s += '<text x="%.1f" y="%.1f" class=vl text-anchor="start">%s</text></g>' % (X(max(a, b)) + 12, y + 4, sg(b))
    return s + '</svg>'
def rows_for(G):
    return [(o['t'], o['then'], o['now'], '%s %s: %s to %s (%+.2fσ in 30 days)' % (o['t'], o['n'], sg(o['then']), sg(o['now']), o['tr']), 'card.html?ticker=' + o['t']) for o in G]
def zone_svg():
    N = A['n']; z0 = [A['over0'], N - A['over0'] - A['under0'], A['under0']]; z1 = [A['nOver'], N - A['nOver'] - A['nUnder'], A['nUnder']]
    labs = ['Overvalued (below −1σ)', 'Normal range', 'Undervalued (above +1σ)']; W, H, x0, x1 = 760, 230, 200, 690; mx = max(z0 + z1)
    s = '<svg viewBox="0 0 %d %d" class=ch role=img>' % (W, H)
    for i, l in enumerate(labs):
        y = 30 + i * 66; s += '<text x="%d" y="%d" class=lb text-anchor=end>%s</text>' % (x0 - 12, y + 20, l)
        for j, (v, c, tag) in enumerate([(z0[i], GRAY, '30 days ago'), (z1[i], [RED, '#6f8f7d', JADE][i], 'Now')]):
            w = (x1 - x0) * v / mx; yy = y + j * 22
            s += '<rect x="%d" y="%d" width="%.1f" height="18" rx="4" fill="%s" opacity="%s"><title>%s, %s: %d names</title></rect><text x="%.1f" y="%d" class=vl>%d</text>' % (x0, yy, w, c, '.55' if j == 0 else '1', l, tag, v, x0 + w + 8, yy + 13, v)
    return s + '</svg>'
LEG = '<div class=lg><span><svg width=14 height=14><circle cx=7 cy=7 r=5 fill="#fff" stroke="%s" stroke-width=2 /></svg> 30 days ago</span><span><svg width=14 height=14><circle cx=7 cy=7 r=6 fill="%s"/></svg> Now, σ higher</span><span><svg width=14 height=14><circle cx=7 cy=7 r=6 fill="%s"/></svg> Now, σ lower</span></div>' % (GRAY, JADE, RED)
sec_rows = [(('%s (%d)' % (k, S[k]['n'])), S[k]['medThen'], S[k]['medNow'], '%s: median %s to %s, median move %s, %d of %d higher' % (k, sg(S[k]['medThen']), sg(S[k]['medNow']), mv(S[k]['medTr']), S[k]['up'], S[k]['n']), None) for k in ORDER]
fin_key = lead
fin = sorted(sorted(SECS[fin_key], key=lambda o: -abs(o['tr']))[:14], key=lambda o: -o['now'])
second = ORDER[1] if cheap == lead else cheap
sec2 = sorted(sorted(SECS[second], key=lambda o: -abs(o['tr']))[:14], key=lambda o: -o['now'])

# ---------- tables
def tbl(G, with_sec=False):
    h = '<table class=t><thead><tr><th class=l>Ticker</th><th class=l>Company</th>' + ('<th class=l>Sector</th>' if with_sec else '') + \
        '<th>σ move, 30 days</th><th>σ 30 days ago</th><th>σ now</th><th>Dividend yield</th><th>10-yr average yield</th><th>Dividend / share</th><th>Stock price</th><th>52-week low</th>' + \
        ('<th>vs 52-week high</th>' if hi_ok else '') + '</tr></thead><tbody>'
    for o in G:
        h += '<tr><td class="l tk"><a href="card.html?ticker=%s">%s</a></td><td class=l>%s</td>%s<td class="%s">%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>%s</tr>' % (
            E(o['t']), E(o['t']), E(o['n']), ('<td class=l>%s</td>' % o['s']) if with_sec else '', 'up' if o['tr'] > 0 else 'dn', mv(o['tr']), sg(o['then']), sg(o['now']),
            pc(o['y']), pc(o['avg']), mo(o['div']), mo(o['px']), mo(o['lo']),
            ('<td>%s</td>' % ('%.0f%%' % ((o['px'] / o['hi'] - 1) * 100) if o['hi'] and o['px'] else '–')) if hi_ok else '')
    return h + '</tbody></table>'
sec_tbl = ''.join('<tr><td class=l>%s</td><td>%d</td><td class="%s">%s</td><td>%d / %d</td><td>%s</td><td><b>%s</b></td><td>%d</td><td>%d</td>%s</tr>' % (
    k, S[k]['n'], 'up' if S[k]['medTr'] > 0 else 'dn', mv(S[k]['medTr']), S[k]['up'], S[k]['dn'], sg(S[k]['medThen']), sg(S[k]['medNow']), S[k]['nUnder'], S[k]['nOver'],
    ('<td>%.0f%%</td>' % S[k]['offHi']) if hi_ok and S[k]['offHi'] is not None else ('<td>–</td>' if hi_ok else '')) for k in ORDER)
cross = ''.join('<tr><td class=l>%s</td><td>%d</td><td class="l wrap">%s</td></tr>' % (lab, len(A[k]), tl(A[k])) for lab, k in [
    ('Into undervalued (crossed above +1σ)', 'intoUnder'), ('Left undervalued (back to +1σ or below)', 'leftUnder'),
    ('Into overvalued (crossed below −1σ)', 'intoOver'), ('Left overvalued (back above −1σ)', 'leftOver'),
    ('Slid below 0σ', 'belowZero'), ('Rose above 0σ', 'aboveZero')])
bysec = ''
for k in ORDER:
    s = S[k]; bits = []
    for lab, key in [('into undervalued', 'intoUnder'), ('left overvalued', 'leftOver'), ('slid below 0σ', 'belowZero'), ('rose above 0σ', 'aboveZero')]:
        if s[key]: bits.append(lab + ': ' + tl(s[key]))
    bysec += '<details><summary><b>%s</b> <span class=m>· median move %s · %d of %d higher · median %s → %s</span></summary>%s<div class=scroll>%s</div></details>' % (
        k, mv(s['medTr']), s['up'], s['n'], sg(s['medThen']), sg(s['medNow']), ('<p class=cr>' + ' · '.join(bits) + '</p>') if bits else '',
        tbl(sorted(SECS[k], key=lambda o: -abs(o['tr']))[:10]))
top10 = sorted(ALL, key=lambda o: -abs(o['tr']))[:10]

# ---------- archive list
os.makedirs('weekly', exist_ok=True)
fname = 'weekly/%s.html' % TODAY.isoformat()
past = sorted({f[:-5] for f in os.listdir('weekly') if re.match(r'\d{4}-\d{2}-\d{2}\.html$', f)} | {TODAY.isoformat()}, reverse=True)
def plabel(d): d = dt.date.fromisoformat(d); return '%s %d, %d' % (d.strftime('%b'), d.day, d.year)
arch = ' · '.join(('<b>%s</b>' % plabel(d)) if d == TODAY.isoformat() else '<a href="https://tools.yieldsigma.com/weekly/%s.html">%s</a>' % (d, plabel(d)) for d in past[:26])

notes = ['σ move: the 30-day change in each stock’s σ (Yield Sigma workbook); σ 30 days ago = σ now minus that move. Moves ranked by size, up or down. Sectors ranked by the median of their names’ moves. Zones: undervalued above +1σ, overvalued below −1σ.',
         'Stock prices, dividend yields, 10-year average yields and 52-week lows: the directory’s data on the day of the report.' + (' 52-week high: the highest daily close over the past year.' if hi_ok else ''),
         'Dividend yield 6 months ago: the yearly dividend amount over the stock price at that month’s end (history file); the list averages are plain averages of the names with both figures.',
         'Stocks only; REITs and funds are not included.']
if not hi_ok: notes.append('52-week high figures are left out this week: the daily price file was not up to date (last day %s).' % (px_last.isoformat() if px_last else 'unknown'))
left = missing + implausible + nosector
if left: notes.append('Left out this week (no σ or no 30-day move on file, an implausible figure, or no sector): %s.' % ', '.join(sorted(left)))

TITLE = 'Weekly σ report · %s' % DATE_LONG
# ---------- share text: one-sentence take (Dec 19, 2026)
_upw = A['medTr'] > 0
TAKE = 'Yield Sigma weekly, %s %d: σ %s across the board. %s led%s.' % (
    TODAY.strftime('%b'), TODAY.day, 'rose' if _upw else 'fell', lead,
    (', and %s is the most undervalued sector' % cheap) if cheap != lead else ' and is the most undervalued sector')
SHARE_URL = 'https://tools.yieldsigma.com/' + fname
page = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<script>(function(){try{if(window.top!==window.self)return;}catch(e){return;}var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=G-1RSYCK579K';document.head.appendChild(s);window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments);};gtag('js',new Date());gtag('config','G-1RSYCK579K');})();</script>
<title>%(title)s · Yield Sigma</title>
<meta name="description" content="Which dividend stocks and sectors moved the most in Yield Sigma terms over the past 30 days: sector moves, zone crossings and the top 10 moves, as of %(date)s.">
<link rel="canonical" href="https://tools.yieldsigma.com/%(canon)s">
<meta property="og:site_name" content="Yield Sigma"><meta property="og:title" content="%(title)s"><meta property="og:type" content="article">
<meta property="og:image" content="https://tools.yieldsigma.com/og-image.png"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%(title)s"><meta name="twitter:image" content="https://tools.yieldsigma.com/og-image.png">
<script src="https://tools.yieldsigma.com/tools-menu.js?v=3"></script>
<style>
:root{--ink:#132419;--muted:#5d6b62;--jade:#1f7a52;--red:#b3412f;--rule:#d9e0db;--bg:#f4f7f5;--paper:#fff;--tint:#eef5f1}
body{margin:0;background:var(--bg);color:var(--ink);font:13px/1.55 "JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
a{color:var(--jade);text-decoration:none}a:hover{text-decoration:underline}
.wrap{position:relative;max-width:960px;margin:0 auto;padding:28px 18px 60px}
h1{font:400 32px/1.2 Georgia,serif;margin:0 0 4px}h1 a{color:var(--jade);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
h2{font:600 16px/1.3 Georgia,serif;margin:32px 0 8px}.sub{color:var(--muted)}.m{color:var(--muted);font-weight:400}
.find{background:var(--tint);border-radius:10px;padding:14px 20px;margin:18px 0}.find>b{font:600 15px/1.35 Georgia,serif}.find ul{padding-left:20px}.find li{margin:12px 0}
.find li>b:first-child{display:block;font:600 15px/1.35 Georgia,serif;margin-bottom:2px}
.card{background:var(--paper);border:1px solid var(--rule);border-radius:12px;padding:16px 18px;margin:16px 0}
.card h3{font:600 15px/1.35 Georgia,serif;margin:0 0 4px}.k{color:var(--muted);margin:0 0 8px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media(max-width:960px){.grid{grid-template-columns:1fr}}
svg.ch{width:100%%;height:auto;display:block}.ax{font-size:11px;fill:var(--muted)}.lb{font-size:12px;fill:var(--ink)}.lk{fill:var(--jade)}.vl{font-size:11px;fill:var(--ink)}.zl{font-size:11px;font-weight:600}
g.rw:hover rect{fill:rgba(98,190,149,.11)}
.lg{display:flex;gap:18px;flex-wrap:wrap;font-size:12px;color:var(--muted);margin:4px 0 8px}.lg span{display:flex;align-items:center;gap:6px}
table.t{border-collapse:collapse;width:100%%;font-variant-numeric:tabular-nums}
.t th{font-weight:600;font-size:11px;color:var(--muted);text-align:right;padding:6px 8px;border-bottom:1px solid var(--rule);white-space:nowrap}
.t td{text-align:right;padding:6px 8px;border-bottom:1px solid var(--rule);white-space:nowrap}.t tbody tr:hover td{background:rgba(98,190,149,.11)}
.t .l{text-align:left}.tk a{font-weight:700}.up{color:var(--jade)}.dn{color:var(--red)}td.wrap{white-space:normal}
details{border-top:1px solid var(--rule);padding:8px 0}summary{cursor:pointer}.cr{margin:8px 0;color:var(--muted)}
.scroll{overflow-x:auto}.note{color:var(--muted);font-size:12px}.note li{margin:4px 0}.arch{color:var(--muted);font-size:12px;margin-top:26px}
.foot{color:var(--muted);font-size:12px;border-top:1px solid var(--rule);margin-top:26px;padding-top:12px}
.shTop{position:absolute;top:28px;right:18px}
.abPill{display:inline-flex;align-items:center;gap:5px;padding:2px 10px;border:1px solid var(--jade);border-radius:999px;background:transparent;color:var(--jade);font:600 11.5px/1.5 inherit;cursor:pointer;white-space:nowrap}
.abPill:hover,.abPill[aria-expanded="true"]{background:rgba(31,122,82,.10)}
.cShare{position:relative;display:inline-flex}
.cShareMenu{display:none;position:absolute;top:calc(100%% + 6px);right:0;z-index:200;min-width:170px;background:var(--paper);border:1px solid var(--rule);border-radius:10px;box-shadow:0 8px 28px rgba(0,0,0,.14);padding:6px}
.cShareMenu.on{display:block}
.cShareMenu button{display:block;width:100%%;text-align:left;border:0;background:none;padding:8px 10px;border-radius:7px;font:600 12.5px/1.2 inherit;color:var(--ink);cursor:pointer;white-space:nowrap}
.cShareMenu button:hover{background:rgba(31,122,82,.12)}
</style></head><body><div class="wrap"><div id="ysToolsSlot" class="ysTSlot"></div>
<div class="shTop"><span class="cShare"><button type="button" class="abPill" data-cshare aria-haspopup="true" aria-expanded="false" aria-label="Share this report"><svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="2.6"/><circle cx="6" cy="12" r="2.6"/><circle cx="18" cy="19" r="2.6"/><path d="M8.4 13.3l7.2 4.3M15.6 6.4L8.4 10.7"/></svg>Share</button><span class="cShareMenu" id="shareMenu" role="menu"></span></span></div>
<h1><a href="https://www.yieldsigma.com" target="_blank" rel="noopener">Yield Sigma™</a> weekly σ report</h1>
<div class="sub">σ moves over the past 30 days, as of %(date)s · %(n)d stocks · from Stardust Capital Labs</div>
<div class="find"><b>What stands out</b><ul>%(points)s</ul></div>
<div class="card"><h3>The list, 30 days apart</h3><p class="k">Median σ %(m0)s → %(m1)s. Names above +1σ: %(u0)d → %(u1)d; below −1σ: %(o0)d → %(o1)d.</p>
<div class="lg"><span><svg width="14" height="14"><rect width="14" height="14" rx="3" fill="#1f7a52"/></svg> Now</span><span><svg width="22" height="14"><line x1="0" x2="22" y1="7" y2="7" stroke="#8f9a93" stroke-width="2" stroke-dasharray="5 4"/></svg> 30 days ago</span><span>Bins of 0.5σ</span></div>%(hist)s</div>
<div class="card"><h3>Sectors, median σ 30 days ago and now</h3><p class="k">Sorted by the median of each name’s move.</p>%(leg)s%(secs)s</div>
<div class="card"><h3>Names in each zone</h3><p class="k">30 days ago (top bar) and now (bottom bar).</p>%(zones)s</div>
<div class="card"><h3>%(lead)s: the biggest moves</h3><p class="k">The %(nl)d largest σ moves in %(lead)s.</p>%(leg)s%(c3)s</div>
<div class="card"><h3>%(second)s: the biggest moves</h3><p class="k">The %(ns)d largest σ moves in %(second)s.</p>%(leg)s%(c4)s</div>
<h2>Sectors, ranked by median σ move</h2><div class="scroll"><table class="t"><thead><tr><th class="l">Sector</th><th>Names</th><th>Median σ move</th><th>Higher / lower</th><th>Median σ 30 days ago</th><th>Median σ now</th><th>Above +1σ</th><th>Below −1σ</th>%(hith)s</tr></thead><tbody>%(sectbl)s</tbody></table></div>
<h2>Zone crossings, all stocks</h2><div class="scroll"><table class="t"><tbody>%(cross)s</tbody></table></div>
<h2>Top 10 σ moves, all stocks</h2><div class="scroll">%(top)s</div>
<h2>Top 10 by sector</h2>%(bysec)s
<h2>Data notes</h2><ul class="note">%(notes)s</ul>
<div class="arch">Past weeks: %(arch)s</div>
<div class="foot">Yield Sigma™ from Stardust Capital Labs. For information only, not investment advice. <a href="https://www.stardustcapital.net/resources/methodology" target="_blank" rel="noopener">Yield Sigma methodology</a> · <a href="https://www.stardustcapital.net/resources/card-field-guide" target="_blank" rel="noopener">Card field guide</a></div>
</div>
<script>
(function(){var D0=%(share)s,D=D0,menu=document.getElementById('shareMenu');if(!menu)return;
menu.innerHTML=[['copy','Copy text and link'],['x','X'],['linkedin','LinkedIn'],['facebook','Facebook'],['reddit','Reddit'],['email','Email']].concat(navigator.share?[['more','More\u2026']]:[]).map(function(o){return '<button type="button" role="menuitem" data-csh="'+o[0]+'">'+o[1]+'</button>';}).join('');
function close(){menu.classList.remove('on');var b=document.querySelector('[data-cshare]');if(b)b.setAttribute('aria-expanded','false');}
function act(how,btn){D=Object.assign({},D0,{url:D0.url+'?utm_source='+({copy:'copy',x:'x',linkedin:'linkedin',facebook:'facebook',reddit:'reddit',email:'email',more:'share'}[how]||'share')});var u=encodeURIComponent(D.url),go=function(x){window.open(x,'_blank','noopener,width=640,height=560');};
try{if(window.gtag)gtag('event','share',{method:how,content_type:'weekly',item_id:D.url});}catch(e){}
if(how==='copy'){var full=D.text+' '+D.url,done=function(){btn.textContent='Copied \u2713';setTimeout(function(){btn.textContent='Copy text and link';close();},1200);};
(navigator.clipboard?navigator.clipboard.writeText(full):Promise.reject()).then(done,function(){var a=document.createElement('textarea');a.value=full;document.body.appendChild(a);a.select();try{document.execCommand('copy');done();}catch(e){}a.remove();});return;}
close();
if(how==='x')go('https://twitter.com/intent/tweet?text='+encodeURIComponent(D.text)+'&url='+u);
else if(how==='linkedin')go('https://www.linkedin.com/sharing/share-offsite/?url='+u);
else if(how==='facebook')go('https://www.facebook.com/sharer/sharer.php?u='+u);
else if(how==='reddit')go('https://www.reddit.com/submit?url='+u+'&title='+encodeURIComponent(D.title));
else if(how==='email')location.href='mailto:?subject='+encodeURIComponent(D.title)+'&body='+encodeURIComponent(D.text+' '+D.url);
else if(how==='more'&&navigator.share)navigator.share({title:D.title,text:D.text,url:D.url}).catch(function(){});}
document.addEventListener('click',function(e){var it=e.target.closest&&e.target.closest('[data-csh]');if(it){e.preventDefault();act(it.getAttribute('data-csh'),it);return;}
var b=e.target.closest&&e.target.closest('[data-cshare]');if(b){e.preventDefault();var on=!menu.classList.contains('on');close();if(on){menu.classList.add('on');b.setAttribute('aria-expanded','true');}return;}
if(!(e.target.closest&&e.target.closest('.cShareMenu')))close();});
document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});})();
</script>
</body></html>
'''
ctx = dict(title=E(TITLE), date=DATE_LONG, n=A['n'], points=''.join('<li>%s</li>' % p for p in pts),
           m0=sg(A['medThen']), m1=sg(A['medNow']), u0=A['under0'], u1=A['nUnder'], o0=A['over0'], o1=A['nOver'],
           hist=hist_svg(), leg=LEG, secs=dumb(sec_rows, -1, 2, 190), zones=zone_svg(), lead=lead, nl=len(fin), c3=dumb(rows_for(fin), -3, 3, 80),
           second=second, ns=len(sec2), c4=dumb(rows_for(sec2), -3, 3, 80),
           hith='<th>Median vs 52-week high</th>' if hi_ok else '', sectbl=sec_tbl, cross=cross, top=tbl(top10, True), bysec=bysec,
           notes=''.join('<li>%s</li>' % n for n in notes), arch=arch,
           share=json.dumps({'text': TAKE, 'url': SHARE_URL, 'title': TITLE}, ensure_ascii=False).replace('</', '<\\/'))
for out, canon in [(fname, fname), ('weekly.html', 'weekly.html')]:
    open(out, 'w', encoding='utf-8').write(page % dict(ctx, canon=canon))
print('weekly report %s: %d stocks, lead %s, 52-week high %s, left out %d' % (TODAY, A['n'], lead, 'on' if hi_ok else 'off', len(left)))
