import contextlib
import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

from scripts import daily_report, fetch_news
from src.huginn_muninn.ingest import feeds
from src.huginn_muninn.ingest.client import ALLOWLIST

NOW = datetime(2026, 12, 13, 8, 0, tzinfo=timezone.utc)


def rss(*items):
    body = ''.join(f'<item><title>{t}</title><link>{l}</link><pubDate>{d}</pubDate></item>'
                   for t, l, d in items)
    return f'<?xml version="1.0"?><rss version="2.0"><channel>{body}</channel></rss>'.encode()


def atom(*entries):
    body = ''.join(f'<entry><title>{t}</title><link rel="alternate" href="{l}"/>'
                   f'<updated>{d}</updated></entry>' for t, l, d in entries)
    return f'<feed xmlns="http://www.w3.org/2005/Atom">{body}</feed>'.encode()


RECENT = 'Sun, 13 Dec 2026 06:30:00 +0000'


class ParseTest(unittest.TestCase):
    def test_rss_and_atom(self):
        r = feeds.records(feeds.parse_feed(rss(('Iran strikes tanker', 'https://www.bbc.com/a', RECENT))), NOW)
        self.assertEqual(r, [{'title': 'Iran strikes tanker', 'url': 'https://www.bbc.com/a',
                              'domain': 'bbc.com', 'seendate': '20261213T063000Z',
                              'sourcecountry': ''}])
        a = feeds.records(feeds.parse_feed(atom(('Oil jumps', 'https://x.example/b',
                                                 '2026-12-13T07:00:00Z'))), NOW)
        self.assertEqual(a[0]['seendate'], '20261213T070000Z')
        self.assertEqual(a[0]['domain'], 'x.example')

    def test_doctype_and_entity_refused(self):
        evil = b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaa">]><rss version="2.0"><channel/></rss>'
        with self.assertRaises(ValueError):
            feeds.parse_feed(evil)
        with self.assertRaises(ValueError):
            feeds.parse_feed(b'<!entity x "y"><rss version="2.0"/>')
        with self.assertRaises(ValueError):
            feeds.parse_feed(evil.decode().encode('utf-16'))

    def test_not_a_feed_and_bad_xml(self):
        with self.assertRaises(ValueError):
            feeds.parse_feed(b'<html/>')
        with self.assertRaises(ET.ParseError):
            feeds.parse_feed(b'<rss')

    def test_size_cap(self):
        with self.assertRaises(ValueError):
            feeds.parse_feed(b'<rss>' + b'a' * feeds.MAX_BYTES + b'</rss>')

        class Big(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        with self.assertRaises(ValueError):
            feeds.fetch_bytes('https://rss.nytimes.com/x.xml',
                              opener=lambda req, timeout=None: Big(b'a' * (feeds.MAX_BYTES + 5)))

    def test_date_window_and_unparseable_dates(self):
        items = feeds.parse_feed(rss(
            ('Fresh', 'https://a.example/1', RECENT),
            ('Old', 'https://a.example/2', 'Mon, 07 Dec 2026 06:00:00 +0000'),
            ('Future', 'https://a.example/3', 'Wed, 30 Dec 2026 06:00:00 +0000'),
            ('Bad date', 'https://a.example/4', 'yesterday-ish'),
            ('Edge in', 'https://a.example/5', 'Fri, 11 Dec 2026 08:30:00 +0000')))
        self.assertEqual([r['title'] for r in feeds.records(items, NOW)], ['Fresh', 'Edge in'])

    def test_html_stripped_from_titles(self):
        items = feeds.parse_feed(rss(('&lt;b&gt;Oil&lt;/b&gt; &amp;amp; gas &lt;script&gt;x&lt;/script&gt;',
                                      'https://a.example/1', RECENT)))
        title = feeds.records(items, NOW)[0]['title']
        self.assertNotIn('<', title)
        self.assertEqual(title, 'Oil & gas x')

    def test_dedupe_by_url_and_title(self):
        arts = feeds.records(feeds.parse_feed(rss(
            ('Oil up', 'https://a.example/1', RECENT),
            ('Other', 'https://a.example/1#frag', RECENT),
            ('OIL UP!', 'https://b.example/2', RECENT),
            ('Different', 'https://b.example/3', RECENT))), NOW)
        self.assertEqual([a['title'] for a in feeds.dedupe(arts)], ['Oil up', 'Different'])

    def test_failing_feed_skipped_and_logged_without_url(self):
        good = rss(('Fresh', 'https://a.example/1', RECENT))

        def fetch(u):
            if 'bad' in u:
                raise OSError('boom')
            if 'xml' in u:
                return b'<rss'
            return good
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            arts, ok = feeds.fetch_all(NOW, feeds=('https://feeds.bbci.co.uk/bad?key=SECRET',
                                                   'https://www.theguardian.com/xml?key=SECRET',
                                                   'https://rss.nytimes.com/ok'), fetch=fetch)
        self.assertEqual((len(arts), ok), (1, 1))
        self.assertIn('feeds.bbci.co.uk: OSError', err.getvalue())
        self.assertNotIn('SECRET', err.getvalue())

    def test_not_allowlisted_or_http_refused(self):
        for u in ('https://evil.example/x', 'http://feeds.bbci.co.uk/x'):
            with self.assertRaises(ValueError):
                feeds.fetch_bytes(u, opener=lambda *a, **k: self.fail('no request'))

    def test_every_feed_host_is_allowlisted(self):
        self.assertTrue(feeds.FEEDS)
        for u in feeds.FEEDS:
            self.assertTrue(u.startswith('https://'))
            self.assertIn(urlsplit(u).hostname, ALLOWLIST)


def item(title, link='https://www.bbc.com/n/1'):
    return {'title': title, 'url': link, 'domain': 'bbc.com',
            'seendate': NOW.strftime('%Y%m%dT%H%M%SZ'), 'sourcecountry': ''}


class MainTest(unittest.TestCase):
    def run_main(self, gdelt, ceo, feed_result, with_old=True):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out, ceo_out = Path(tmp.name) / 'latest.json', Path(tmp.name) / 'ceo.json'
        self.tech_out = Path(tmp.name) / 'tech.json'
        if with_old:
            out.write_text('OLD', encoding='utf-8')
        calls = iter([gdelt, ceo])

        def get(target, *a, **k):
            r = next(calls)
            if isinstance(r, Exception):
                raise r
            return r
        real_ceo = fetch_news.fetch_ceo
        with mock.patch.object(fetch_news, 'get', get), \
                mock.patch.object(fetch_news, 'CEO_OUT', ceo_out), \
                mock.patch.object(fetch_news, 'fetch_ceo',
                                  lambda **k: real_ceo(ceo_out, getter=lambda: get(None),
                                                       sleep=lambda s: None, **k)), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = fetch_news.main(out=out, fetch_feeds=lambda: feed_result, tech_out=self.tech_out)
        return code, out, ceo_out

    def test_filters(self):
        self.assertTrue(fetch_news.conflict_relevant('Iran missile attack hits tanker'))
        self.assertTrue(fetch_news.conflict_relevant('Oil prices rise as Saudi cuts output'))
        self.assertTrue(fetch_news.conflict_relevant('Equinor halts North Sea oil field'))
        self.assertFalse(fetch_news.conflict_relevant('Election results in France'))
        self.assertFalse(fetch_news.conflict_relevant('Iran wins football match'))
        self.assertTrue(fetch_news.ceo_relevant('Acme CEO steps down'))
        self.assertFalse(fetch_news.ceo_relevant('CEO announces new product'))

    def test_tech_filter(self):
        yes = ('Hacked exchange loses $200m', 'Hackers hit bank', 'Major cyber-attack on hospitals',
               'New zero-day in Chrome', 'Cyber attacks rise', 'Data breach at retailer',
               'Security breaches up', 'Ransomware gang leaks files', 'Quantum computer record',
               'Cloud outage hits AWS', 'Crypto exchange funds stolen', 'Bitcoin wallet drained',
               'Critical vulnerabilities in routers', 'Hacking group arrested', 'Exploited flaw patched',
               'Security flaw lets attackers take over routers', 'Phishing campaign targets banks',
               'Hackers stole $1.5bn in ether from exchange')
        no = ('Power outage hits Texas', 'Blackout and outage in Kyiv', 'Ceasefire breach in Gaza',
              'CISA Adds One Known Exploited Vulnerability to Catalog',
              'CISA Adds Two Known Exploited Vulnerabilities to Catalog',
              'Stock exchange hits record high', 'Hackney council budget', 'Election results in France',
              # review round 18: bare 'exchange' let these through
              'Stock exchange chief: market theft concerns', 'Exchange rate: pound slips after theft of momentum',
              'Bug in the garden: pests return')
        for t in yes:
            self.assertTrue(fetch_news.tech_relevant(t), t)
        for t in no:
            self.assertFalse(fetch_news.tech_relevant(t), t)

    def test_tech_json_written_from_feeds_even_with_gdelt_failing(self):
        feed_items = [item('Ransomware hits hospital'), item('Local bake sale', 'https://www.bbc.com/n/2')]
        code, _, _ = self.run_main(OSError('429'), OSError('429'), (feed_items, 4))
        self.assertEqual(code, 0)
        data = json.loads(self.tech_out.read_text(encoding='utf-8'))
        self.assertEqual([a['title'] for a in data['articles']], ['Ransomware hits hospital'])
        self.assertEqual(data['sources'], {'gdelt': 'none', 'feeds': 4})
        self.assertIn('fetched_at', data)

    def test_tech_json_written_with_zero_items_when_a_feed_worked(self):
        code, _, _ = self.run_main(OSError('429'), OSError('429'), ([item('Local bake sale')], 1))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.tech_out.read_text(encoding='utf-8'))['articles'], [])

    def test_tech_json_not_written_when_every_feed_failed(self):
        code, _, _ = self.run_main([item('Oil up')], OSError('x'), ([], 0))
        self.assertEqual(code, 0)   # exit code rule unchanged: GDELT worked
        self.assertFalse(self.tech_out.exists())
        code, _, _ = self.run_main(OSError('429'), OSError('429'), ([], 0))
        self.assertEqual(code, 1)
        self.assertFalse(self.tech_out.exists())

    def test_tech_json_write_failure_does_not_stop_the_run(self):
        # Review round 18: an OSError writing tech.json crashed main before latest.json.
        orig = fetch_news.write

        def write(path, *a, **k):
            if path.name == 'tech.json':
                raise PermissionError('denied')
            return orig(path, *a, **k)
        with mock.patch.object(fetch_news, 'write', write):
            code, out, ceo_out = self.run_main([item('Oil up')], [item('Acme CEO steps down')],
                                               ([item('Ransomware hits hospital')], 1))
        self.assertEqual(code, 0)
        self.assertNotEqual(out.read_text(encoding='utf-8'), 'OLD')
        self.assertTrue(ceo_out.exists())

    def test_new_feeds_present(self):
        for host in ('therecord.media', 'www.bleepingcomputer.com', 'www.cisa.gov', 'decrypt.co'):
            self.assertTrue(any(urlsplit(u).hostname == host for u in feeds.FEEDS), host)
        self.assertIn('https://feeds.bbci.co.uk/news/technology/rss.xml', feeds.FEEDS)
        self.assertIn('https://www.theguardian.com/uk/technology/rss', feeds.FEEDS)

    def test_gdelt_failed_feeds_ok_writes_files_and_exits_zero(self):
        feed_items = [item('Iran missile attack hits tanker'), item('Local bake sale'),
                      item('Apple CEO steps down', 'https://www.bbc.com/n/2')]
        code, out, ceo_out = self.run_main(OSError('429'), OSError('429'), (feed_items, 3))
        self.assertEqual(code, 0)
        data = json.loads(out.read_text(encoding='utf-8'))
        self.assertEqual([a['title'] for a in data['articles']], ['Iran missile attack hits tanker'])
        self.assertEqual(data['sources'], {'gdelt': 'failed', 'feeds': 3})
        self.assertIn('fetched_at', data)
        ceo = json.loads(ceo_out.read_text(encoding='utf-8'))
        self.assertEqual([a['title'] for a in ceo['articles']], ['Apple CEO steps down'])

    def test_gdelt_and_feeds_merge_and_dedupe(self):
        g = [item('Iran missile attack hits tanker')]
        code, out, _ = self.run_main(g, OSError('x'), ([item('Iran missile attack hits tanker!',
                                                             'https://other.example/1'),
                                                        item('Houthi drone attack in Red Sea',
                                                             'https://other.example/2')], 2))
        self.assertEqual(code, 0)
        data = json.loads(out.read_text(encoding='utf-8'))
        self.assertEqual(len(data['articles']), 2)
        self.assertEqual(data['sources'], {'gdelt': 'ok', 'feeds': 2})

    def test_both_failing_exits_one_and_keeps_old_file(self):
        code, out, ceo_out = self.run_main(OSError('429'), OSError('429'), ([], 0))
        self.assertEqual(code, 1)
        self.assertEqual(out.read_text(encoding='utf-8'), 'OLD')
        self.assertFalse(ceo_out.exists())

    def test_feed_crash_never_fails_the_run(self):
        def boom():
            raise RuntimeError('x')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name) / 'latest.json'
        with mock.patch.object(fetch_news, 'get', return_value=[item('Oil up')]), \
                mock.patch.object(fetch_news, 'fetch_ceo', lambda **k: True), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(fetch_news.main(out=out, fetch_feeds=boom), 0)
        self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['sources']['feeds'], 0)


class PublishEscapeTest(unittest.TestCase):
    def test_malicious_feed_title_is_escaped_in_the_brief(self):
        now = datetime.now(timezone.utc)
        evil = [('Iran attack <script>alert(1)</script> [click](javascript:alert(1)) {{ x }}',
                 'https://www.bbc.com/n/9', now.strftime('%a, %d %b %Y %H:%M:%S +0000'))]
        arts, _ = feeds.fetch_all(now, feeds=('https://rss.nytimes.com/x',),
                                  fetch=lambda u: rss(*[(t.replace('<', '&lt;').replace('>', '&gt;'), l, d)
                                                        for t, l, d in evil]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'latest.json'
            path.write_text(json.dumps({'fetched_at': now.isoformat(), 'articles': arts}), encoding='utf-8')
            text = '\n'.join(daily_report.news_lines(now.date(), path))
        self.assertIn('Iran attack', text)
        self.assertNotIn('<script', text)
        self.assertNotIn('](javascript:', text)
        self.assertNotIn('{{', text)


if __name__ == '__main__':
    unittest.main()


class ReviewRound15Test(unittest.TestCase):
    """Review round 15 (13 December 2026), see REVIEW.md."""

    def test_extreme_date_skips_item_not_every_feed(self):
        good = rss(('Iran threatens Strait of Hormuz as oil jumps', 'https://www.bbc.com/a', RECENT))
        bad = rss(('Odd item', 'https://www.bbc.com/b', 'Fri, 31 Dec 9999 23:00:00 -0500'))
        self.assertIsNone(feeds.parse_date('9999-12-31T23:59:59-05:00'))
        bodies = {'https://feeds.bbci.co.uk/a.xml': good, 'https://feeds.bbci.co.uk/b.xml': bad}
        arts, n_ok = feeds.fetch_all(NOW, feeds=list(bodies), fetch=bodies.__getitem__)
        self.assertEqual(n_ok, 2)
        self.assertEqual(len(arts), 1)

    def test_unexpected_error_in_one_feed_keeps_the_others(self):
        good = rss(('Oil tanker hit in Red Sea', 'https://www.bbc.com/a', RECENT))

        def fetch(u):
            if u.endswith('bad'):
                raise RuntimeError('boom')
            return good
        with contextlib.redirect_stderr(io.StringIO()):
            arts, n_ok = feeds.fetch_all(NOW, feeds=['https://x/bad', 'https://x/good'], fetch=fetch)
        self.assertEqual((len(arts), n_ok), (1, 1))

    def test_strip_html_is_fast_on_many_open_brackets(self):
        import time
        start = time.monotonic()
        feeds.strip_html('<' * 40000)
        self.assertLess(time.monotonic() - start, 0.5)

    def test_relevance_filter_plurals_gas_and_oil_market(self):
        for t in ('Houthis hit two tankers', 'Kuwait refineries shut', 'Norway gas exports hit record',
                  'Equinor shuts North Sea platform', 'Brent crude climbs on OPEC+ cut'):
            self.assertTrue(fetch_news.conflict_relevant(t), t)
        for t in ('UK inflation rises', 'Norway election result', 'US gas prices fall'):
            self.assertFalse(fetch_news.conflict_relevant(t), t)

    def test_atom_prefers_published_over_updated(self):
        body = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Old story</title>'
                '<link href="https://x.example/a"/><published>2026-01-01T00:00:00Z</published>'
                '<updated>2026-12-13T07:00:00Z</updated></entry></feed>').encode()
        self.assertEqual(feeds.records(feeds.parse_feed(body), NOW), [])

    def test_exit_inside_brexit_is_not_a_ceo_exit(self):
        self.assertFalse(fetch_news.ceo_relevant('Bank chief executive warns on Brexit costs'))
        self.assertTrue(fetch_news.ceo_relevant('Nvidia CEO leaves the company'))

    def test_slow_download_is_cut_off(self):
        class Slow:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n):
                return b'x'
        with mock.patch.object(feeds, 'DEADLINE', -1):
            with self.assertRaises(TimeoutError):
                feeds.fetch_bytes('https://feeds.bbci.co.uk/news/world/rss.xml', opener=lambda r, timeout: Slow())
