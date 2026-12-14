"""Yield Sigma(TM) sitemap (Stardust Capital Labs).
Writes sitemap.xml for tools.yieldsigma.com: the tool pages, plus one card page and one history page
for every stock and REIT in the Gist's history.csv. Funds are left out (they have no card).
Run daily by .github/workflows/sitemap.yml; no human input."""
import re, sys, urllib.request, datetime
from xml.sax.saxutils import escape

GIST = 'https://gist.githubusercontent.com/feurgabi-create/94abe3b6de993ea6a6e888053b242b82/raw/history.csv'
BASE = 'https://tools.yieldsigma.com/'
PAGES = ['directory.html', 'heat-map-stocks.html', 'heat-map-reits.html', 'card-macro.html',
         'card-undervalued.html', 'card-overvalued.html', 'card-reits.html', 'card-stock-of-the-day.html',
         'compound-calculator.html', 'etf.html', 'yield-sigma-history.html']

txt = urllib.request.urlopen(GIST, timeout=60).read().decode('utf-8')
lines = txt.splitlines()
head = lines[0].split('\t')
if head[0] != 'ticker':
    sys.exit('history.csv header not recognized; sitemap left as is')
funds = set(re.search(r"var L='([^']*)'", open('funds.js', encoding='utf-8').read()).group(1).split())
tick = sorted({l.split('\t')[0].strip().upper() for l in lines[1:] if l.strip()} - funds - {''})
if len(tick) < 200:
    sys.exit(f'only {len(tick)} tickers found; sitemap left as is')

today = datetime.date.today().isoformat()
urls = [BASE + p for p in PAGES]
for t in tick:
    urls.append(BASE + 'card.html?ticker=' + t)
    urls.append(BASE + 'yield-sigma-history.html?t=' + t)
out = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
out += [f'  <url><loc>{escape(u)}</loc><lastmod>{today}</lastmod></url>' for u in urls]
out.append('</urlset>')
open('sitemap.xml', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(f'{len(tick)} names, {len(urls)} addresses')
