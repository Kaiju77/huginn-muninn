"""Public news feeds (RSS 2.0 / Atom) as a second headline source.

Used when GDELT refuses the fetch (HTTP 429). No key, no account. Each item
becomes the same article record GDELT gives (title, url, domain, seendate,
sourcecountry) so every consumer works unchanged. A failing feed is skipped
and logged as host + error class only; feeds never fail a run.

Standard library only. A document over ``MAX_BYTES`` or with a DOCTYPE or
entity declaration is refused before parsing (entity-expansion attacks).
"""

import html
import http.client
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from src.huginn_muninn.ingest.client import ALLOWLIST

# Each of these was opened and returned a valid feed on 13 December 2026.
# Checked and not used: France 24 and NPR (valid, but left out to keep the list short).
FEEDS = (
    'https://feeds.bbci.co.uk/news/world/rss.xml',
    'https://feeds.bbci.co.uk/news/business/rss.xml',
    'https://www.theguardian.com/world/rss',
    'https://www.theguardian.com/uk/business/rss',
    'https://www.aljazeera.com/xml/rss/all.xml',
    'https://rss.nytimes.com/services/xml/rss/nyt/World.xml',
    'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml',
    'https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362',
    'https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10001147',
    # Tech, security and crypto feeds, opened on 13 December 2026 (HTTP 200, valid RSS,
    # no DOCTYPE, under 1 MB). Item 6a; they feed data/news/tech.json.
    'https://feeds.bbci.co.uk/news/technology/rss.xml',
    'https://www.theguardian.com/uk/technology/rss',
    'https://therecord.media/feed',
    'https://www.bleepingcomputer.com/feed/',
    'https://www.cisa.gov/cybersecurity-advisories/alerts.xml',
    'https://decrypt.co/feed',
)
MAX_BYTES = 2_000_000
TIMEOUT = 20
DEADLINE = 60   # seconds for one whole feed download (TIMEOUT is per socket read)
WINDOW_HOURS = 48
FAILURES = (OSError, http.client.HTTPException, ValueError, ET.ParseError)


def host_of(url):
    return (urllib.parse.urlsplit(url).hostname or '').lower()


def describe(feed_url, err):
    """Host and error class only: never the URL path or query."""
    code = getattr(err, 'code', None)
    kind = f'{type(err).__name__} {code}' if isinstance(code, int) else type(err).__name__
    return f'{host_of(feed_url)}: {kind}'


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_bytes(feed_url, timeout=TIMEOUT, opener=None):
    """The feed body, at most MAX_BYTES. https and allowlisted hosts only; no redirects."""
    parts = urllib.parse.urlsplit(feed_url)
    if parts.scheme != 'https' or host_of(feed_url) not in ALLOWLIST or parts.username:
        raise ValueError('not allowlisted')
    open_ = opener or urllib.request.build_opener(_NoRedirect).open
    req = urllib.request.Request(feed_url, headers={'User-Agent': 'HuginnMuninn/1.0'})
    try:
        resp = open_(req, timeout=timeout)
    except urllib.error.HTTPError as err:   # includes a refused redirect
        err.close()
        raise
    start, chunks, size = time.monotonic(), [], 0
    with resp:
        while size <= MAX_BYTES:
            chunk = resp.read(65536)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if time.monotonic() - start > DEADLINE:
                raise TimeoutError('feed download too slow')
    body = b''.join(chunks)
    if len(body) > MAX_BYTES:
        raise ValueError('feed too large')
    return body


def _local(tag):
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def _text(el):
    return ''.join(el.itertext()).strip() if el is not None else ''


def strip_html(text):
    text = re.sub(r'<[^<>]*>', ' ', text or '')
    return re.sub(r'\s+', ' ', html.unescape(text)).strip()


def parse_date(text):
    """An aware UTC datetime from RFC 822 or ISO 8601, or None."""
    text = (text or '').strip()
    if not text:
        return None
    bad = (TypeError, ValueError, IndexError, OverflowError)
    try:
        dt = parsedate_to_datetime(text)
    except bad:
        dt = None
    try:
        if dt is None:
            dt = datetime.fromisoformat(text.replace('Z', '+00:00'))
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    except bad:   # e.g. year 9999 with a negative offset
        return None


def _atom_link(entry):
    best = ''
    for el in entry:
        if _local(el.tag) == 'link':
            rel = el.get('rel', 'alternate')
            if rel == 'alternate' and el.get('href'):
                return el.get('href').strip()
            best = best or (el.get('href') or '').strip()
    return best


def parse_feed(body):
    """[(title, url, datetime)] from RSS 2.0 or Atom bytes. Items with no title,
    an unusable link or an unparseable date are skipped. Raises ValueError for
    a DOCTYPE/ENTITY, oversize body or a document that is not a feed."""
    if len(body) > MAX_BYTES:
        raise ValueError('feed too large')
    # NULs removed so a UTF-16 document cannot hide the marker.
    head = body.decode('utf-8', errors='replace').replace('\x00', '').upper()
    if '<!DOCTYPE' in head or '<!ENTITY' in head:
        raise ValueError('DOCTYPE or ENTITY refused')
    root = ET.fromstring(body)
    kind = _local(root.tag)
    out = []
    if kind == 'rss' or kind == 'RDF':
        items = [el for el in root.iter() if _local(el.tag) == 'item']
        for it in items:
            f = {_local(c.tag): c for c in it}
            out.append((_text(f.get('title')), _text(f.get('link')),
                        parse_date(_text(f.get('pubDate')) or _text(f.get('date')))))
    elif kind == 'feed':
        for it in (el for el in root if _local(el.tag) == 'entry'):
            f = {_local(c.tag): c for c in it}
            out.append((_text(f.get('title')), _atom_link(it),
                        parse_date(_text(f.get('published')) or _text(f.get('updated')))))
    else:
        raise ValueError('not an RSS or Atom feed')
    return out


def normalized(title):
    return re.sub(r'[^a-z0-9]+', ' ', title.lower()).strip()


def records(items, now, hours=WINDOW_HOURS):
    """Article records (GDELT's shape) for items in the last ``hours`` hours."""
    out = []
    for title, link, when in items:
        title = strip_html(title)
        if not title or not link.startswith(('http://', 'https://')) or when is None:
            continue
        if not (now - timedelta(hours=hours) <= when <= now + timedelta(hours=1)):
            continue
        domain = host_of(link)
        domain = domain[4:] if domain.startswith('www.') else domain
        out.append({'title': title, 'url': link, 'domain': domain,
                    'seendate': when.strftime('%Y%m%dT%H%M%SZ'), 'sourcecountry': ''})
    return out


def dedupe(articles):
    """First occurrence wins; same URL (no fragment) or same normalized title is dropped."""
    seen_url, seen_title, out = set(), set(), []
    for a in articles:
        u = a['url'].split('#', 1)[0]
        t = normalized(a['title'])
        if u in seen_url or (t and t in seen_title):
            continue
        seen_url.add(u)
        seen_title.add(t)
        out.append(a)
    return out


def fetch_all(now=None, feeds=FEEDS, fetch=fetch_bytes):
    """(articles, n_ok): every feed fetched once; a failing feed is skipped and logged."""
    now = now or datetime.now(timezone.utc)
    articles, n_ok = [], 0
    for feed_url in feeds:
        try:
            articles += records(parse_feed(fetch(feed_url)), now)
            n_ok += 1
        except Exception as err:   # one broken feed never costs the others
            print(f'feed skipped: {describe(feed_url, err)}', file=sys.stderr)
    return dedupe(articles), n_ok
