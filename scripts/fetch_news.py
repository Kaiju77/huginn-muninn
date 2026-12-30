#!/usr/bin/env python3
"""Fetch the last day's oil and Middle East headlines.

    python scripts/fetch_news.py            # writes data/news/latest.json, ceo.json and tech.json

Two sources, no key: the GDELT DOC API and a fixed list of public news feeds
(src/huginn_muninn/ingest/feeds.py). GDELT often refuses shared runner
addresses (HTTP 429), so feed items that pass the relevance filters are merged
in, and when GDELT fails the feeds alone fill the files. Only when GDELT and
every feed fail is the old file kept and the exit code 1; the report then says
news is unavailable.
"""

import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn import candidates  # noqa: E402
from src.huginn_muninn import ceo_exit  # noqa: E402
from src.huginn_muninn.ceo_exit import CEO_WORDS, LEAVES  # noqa: E402,F401
from src.huginn_muninn import world_conflicts  # noqa: E402
from src.huginn_muninn.ingest import feeds  # noqa: E402
OUT = ROOT / 'data' / 'news' / 'latest.json'
ENDPOINT = 'https://api.gdeltproject.org/api/v2/doc/doc'
QUERY = ('(oil OR crude OR brent OR opec OR "natural gas" OR lng) '
         '(iran OR israel OR saudi OR iraq OR yemen OR houthi OR gaza OR lebanon '
         'OR syria OR hormuz OR "red sea" OR qatar OR uae OR libya '
         'OR norway OR equinor OR "north sea") sourcelang:english')
# A second, separate query for the ceo-exit category; its failure never fails the run.
CEO_QUERY = ('(ceo OR "chief executive") (resigns OR resigned OR ousted OR "steps down" '
             'OR fired OR "forced out" OR "dies" OR leaves OR ouster OR replaced OR "steps aside") '
             'sourcelang:english')
CEO_OUT = ROOT / 'data' / 'news' / 'ceo.json'
# Tech, security and crypto headlines (item 6a): feeds only, no GDELT query.
GENERAL_NEWS = ('bbc.co.uk', 'bbc.com', 'theguardian.com', 'aljazeera.com', 'nytimes.com', 'cnbc.com')
TECH_OUT = ROOT / 'data' / 'news' / 'tech.json'


def url(query=QUERY, timespan='1d', maxrecords=75):
    return ENDPOINT + '?' + urllib.parse.urlencode({
        'query': query, 'mode': 'ArtList', 'format': 'json',
        'timespan': timespan, 'maxrecords': str(maxrecords), 'sort': 'DateDesc',
    })


def parse(body):
    """Articles from a GDELT ArtList response. An empty body, an object without
    an ``articles`` list, or an error object is a failure, not "no news": the
    query is broad enough that a real day always has matches."""
    text = body.decode('utf-8', errors='replace').strip()
    if not text:
        raise ValueError('empty GDELT response')
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get('articles'), list):
        raise ValueError('GDELT response has no articles list')
    keep = [{k: str(a.get(k) or '') for k in ('title', 'url', 'domain', 'seendate',
                                              'sourcecountry')}
            for a in data['articles'] if isinstance(a, dict)]
    keep = [a for a in keep if a['title'].strip() and a['url'].startswith('http')]
    if not keep:
        raise ValueError('GDELT returned no usable articles')
    return keep


# OSError covers URLError, timeouts, resets and TLS errors.
FAILURES = (OSError, http.client.HTTPException, ValueError)
PERMANENT = (400, 401, 403, 404)   # retrying cannot help
WAITS = (20, 60, 150)   # seconds; GDELT rate-limits shared runner addresses (HTTP 429)


def get(target, waits=WAITS, opener=urllib.request.urlopen, sleep=time.sleep):
    """The parsed articles. A failed call, a rate-limit page or an unusable body
    is retried after each wait in ``waits``; the last error is raised."""
    for attempt in range(len(waits) + 1):
        try:
            with opener(target, timeout=60) as resp:
                return parse(resp.read())
        except FAILURES as err:
            code = getattr(err, 'code', None)
            if hasattr(err, 'close'):
                err.close()
            if attempt == len(waits) or code in PERMANENT:
                raise
            print(f'GDELT attempt {attempt + 1} failed: {describe(err)}; retrying',
                  file=sys.stderr)
            sleep(waits[attempt])


def describe(err):
    """Error class plus the HTTP status. Never the URL or the body."""
    code = getattr(err, 'code', None)
    return f'{type(err).__name__} {code}' if isinstance(code, int) else type(err).__name__


ENERGY = ('oil', 'crude', 'brent', 'opec', 'gas', 'natural gas', 'lng', 'pipeline', 'refinery', 'tanker')
# Oil-market words that are relevant with no region word (Brent, WTI, OPEC moves).
OIL_MARKET = ('crude', 'brent', 'wti', 'opec')
NORWAY = ('norway', 'norwegian', 'equinor', 'north sea')


def _word_pattern(w):
    """Whole word, plurals allowed: tanker(s), refinery/refineries."""
    stem = re.escape(w[:-1]) + r'(?:y|ies)' if w.endswith('y') else re.escape(w) + r'(?:s|es)?'
    return r'(?<![a-z])' + stem + r'(?![a-z])'


def _has_word(low, words):
    return any(re.search(_word_pattern(w), low) for w in words)


def conflict_relevant(title):
    """Feed headline kept for latest.json: a Middle East/Gulf region word AND an
    escalation word or an energy word, or a Norway/North Sea word AND an energy
    word. About what GDELT's QUERY asks for, without all of world news."""
    low = title.lower()
    energy = _has_word(low, ENERGY)
    if candidates.regions_of(title):
        return energy or candidates.is_escalation(title)
    if _has_word(low, OIL_MARKET) or _has_word(low, ('equinor',)):
        return True
    return energy and _has_word(low, NORWAY)


def ceo_relevant(title):
    """Feed headline kept for ceo.json: CEO words and a leaving word (the
    company check happens later in ceo_candidates)."""
    low = title.lower() + ' '
    return ceo_exit.leaving_ceo(low)


TECH_WORDS = ('hack', 'hacks', 'hacked', 'hacker', 'hacking', 'ransomware', 'zero-day', 'phishing',
              'cyberattack', 'cyber-attack', 'cyber attack', 'malware', 'vulnerability',
              'exploit', 'exploited', 'quantum', 'encryption')
BREACH_WORDS = ('breach', 'breached')
BREACH_CONTEXT = ('data', 'security', 'cyber', 'customer', 'records', 'systems')
# No bare 'exchange': "stock exchange" and "exchange rate" are not crypto.
CRYPTO_WORDS = ('crypto', 'bitcoin', 'ethereum', 'defi', 'wallet', 'token', 'stablecoin')
FLAW_WORDS = ('flaw', 'bug')
FLAW_CONTEXT = ('security', 'critical', 'software', 'chip', 'chips', 'processor', 'attackers')
THEFT_WORDS = ('stolen', 'stole', 'drained', 'heist', 'theft')
NOT_AN_OUTAGE = ('power', 'electricity', 'blackout')
# CISA's routine catalog notices ("Adds One Known Exploited Vulnerability to Catalog").
_CISA_ROUTINE = re.compile(r'\badds\b.*known exploited vulnerabilit.*\bto catalog\b')


def tech_relevant(title):
    """Feed headline kept for tech.json: a hack, ransomware, zero-day, cyberattack,
    malware, vulnerability, exploit, quantum or encryption word; a breach with a
    data/security word; an outage that is not a power cut; or a crypto word with
    a theft word."""
    low = title.lower()
    if _CISA_ROUTINE.search(low):
        return False
    if _has_word(low, TECH_WORDS):
        return True
    if _has_word(low, BREACH_WORDS) and _has_word(low, BREACH_CONTEXT):
        return True
    if _has_word(low, FLAW_WORDS) and _has_word(low, FLAW_CONTEXT):
        return True
    if _has_word(low, ('outage',)) and not _has_word(low, NOT_AN_OUTAGE):
        return True
    return _has_word(low, CRYPTO_WORDS) and _has_word(low, THEFT_WORDS)


def merge(first, extra):
    return feeds.dedupe(list(first) + list(extra))


def write(path, query, articles, sources):
    payload = {'fetched_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
               'query': query, 'sources': sources, 'articles': articles}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding='utf-8')


def main(out=OUT, fetch_feeds=feeds.fetch_all, tech_out=None, world_out=None):
    gdelt = None
    try:
        gdelt = get(url())
    except FAILURES as err:
        print(f'GDELT news failed: {describe(err)}', file=sys.stderr)
    try:
        items, n_ok = fetch_feeds()
    except Exception as err:   # feeds never fail the run
        print(f'feeds failed: {type(err).__name__}', file=sys.stderr)
        items, n_ok = [], 0
    tech_out = tech_out or TECH_OUT
    if n_ok > 0:   # written even with zero hits; with every feed failed the old file stays
        tech = [a for a in items if tech_relevant(a.get('title') or '')]
        try:
            write(tech_out, 'feeds only (tech_relevant)', tech, {'gdelt': 'none', 'feeds': n_ok})
            print(f'{len(tech)} tech headlines')
        except OSError as err:   # tech headlines never stop the conflict and CEO files
            print(f'tech headlines not written: {type(err).__name__}', file=sys.stderr)
    # Conflicts outside the Middle East: headlines only. Not written when just the tech feeds answered.
    if any((a.get('domain') or '').endswith(GENERAL_NEWS) for a in items):
        world = [a for a in items if world_conflicts.relevant(a.get('title') or '')
                 and not tech_relevant(a['title'])]
        try:
            write(world_out or Path(out).with_name('world.json'), 'feeds only (world_conflicts.relevant)',
                  world, {'gdelt': 'none', 'feeds': n_ok})
            print(f'{len(world)} headlines on conflicts elsewhere')
        except OSError as err:
            print(f'conflicts elsewhere not written: {type(err).__name__}', file=sys.stderr)
    if gdelt is None and n_ok == 0:
        print('news not written: GDELT and every feed failed', file=sys.stderr)
        fetch_ceo()   # independent query: still try it
        return 1
    sources = {'gdelt': 'ok' if gdelt is not None else 'failed', 'feeds': n_ok}
    articles = merge(gdelt or [], [a for a in items if conflict_relevant(a['title'])])
    write(out, QUERY, articles, sources)
    print(f'{len(articles)} articles (gdelt {sources["gdelt"]}, {n_ok} feeds)')
    fetch_ceo(extra=[a for a in items if ceo_relevant(a['title'])], sources_feeds=n_ok)
    return 0


def fetch_ceo(out=CEO_OUT, getter=None, sleep=time.sleep, extra=(), sources_feeds=0):
    """Headlines about CEOs leaving, for the ceo-exit candidates in the brief.
    ``extra`` are feed items already filtered; with them the file is written
    even when the GDELT CEO query fails."""
    getter = getter or get
    sleep(6)   # GDELT asks for one request every 5 seconds
    gdelt = None
    try:
        gdelt = getter(url(CEO_QUERY, maxrecords=100)) if getter is get else getter()
    except FAILURES as err:
        print(f'ceo headlines from GDELT failed: {describe(err)}', file=sys.stderr)
    if gdelt is None and not sources_feeds:
        print('ceo headlines not written', file=sys.stderr)
        return False
    articles = merge(gdelt or [], extra)
    write(out, CEO_QUERY, articles,
          {'gdelt': 'ok' if gdelt is not None else 'failed', 'feeds': sources_feeds})
    print(f'{len(articles)} ceo headlines')
    return True


if __name__ == '__main__':
    sys.exit(main())
