import contextlib
import io
import json
import os
import tempfile
import traceback
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from scripts import fetch_sec_filings
from src.huginn_muninn import ceo_exit, sec_filings as sec

NOW = datetime(2026, 12, 13, 6, tzinfo=timezone.utc)
CONTACT = 'private-contact@example.invalid'
APPLE = {'AAPL': 320193}


def submissions(*rows, ticker='AAPL', name='Apple'):
    recent = dict(form=[], filingDate=[], items=[], acceptanceDateTime=[],
                  accessionNumber=[], primaryDocument=[])
    for i, (form, day, items) in enumerate(rows):
        recent['form'].append(form)
        recent['filingDate'].append(day)
        recent['items'].append(items)
        recent['acceptanceDateTime'].append(day + 'T12:00:00Z')
        recent['accessionNumber'].append(f'0000320193-26-{i:06d}')
        recent['primaryDocument'].append('report.htm')
    return io.BytesIO(json.dumps(dict(name=name, tickers=[ticker],
                                      filings=dict(recent=recent))).encode())


def error(status):
    return HTTPError('https://data.sec.gov/', status, CONTACT, {}, None)


class FilingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'news' / 'sec_8k.json'

    def run_script(self, responses, ciks=APPLE, contact=CONTACT):
        opener = Mock(side_effect=responses)
        waits = []
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, EDGAR_CONTACT=contact), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            result = fetch_sec_filings.main(['--today', '2026-12-13'], out=self.path, ciks=ciks,
                                            opener=opener, sleep=waits.append, clock=lambda: NOW)
        self.assertEqual(result, 0)
        self.assertNotIn(CONTACT, out.getvalue() + err.getvalue())
        for path in self.path.parent.parent.rglob('*'):
            if path.is_file():
                self.assertNotIn(CONTACT.encode(), path.read_bytes())
        return opener, waits, out.getvalue().strip()

    def test_reflected_contact_any_case_and_non_ascii_accession(self):
        # Review round 19: an upper-cased echo of the contact is caught too.
        responses = [submissions(('8-K', '2026-12-13', '5.02'), name='X ' + CONTACT.upper()),
                     submissions(ticker='AMD')]
        self.run_script(responses, dict(APPLE, AMD=2488))
        self.assertNotIn(CONTACT.upper(), self.path.read_text())
        self.assertEqual(json.loads(self.path.read_text())['companies_failed'], ['AAPL'])
        data = json.loads(submissions(('8-K', '2026-12-13', '5.02')).read())
        data['filings']['recent']['accessionNumber'] = ['\u0661\u0662']
        with self.assertRaises(ValueError):
            sec.recent_filings(data, 'AAPL', 320193, datetime(2026, 12, 13).date())

    def test_coverage(self):
        self.assertEqual(set(sec.CIKS), set(ceo_exit.LARGE_COMPANIES.values()) |
                         set(ceo_exit.CATALOG_NAMES))
        self.assertEqual(len(sec.CIKS), 59)

    def test_filter_order_and_documents(self):
        body = submissions(('8-K', '2026-12-11', '9.01, 5.02'), ('8-K/A', '2026-12-13', '5.02'),
                           ('8-K', '2026-12-10', '5.02'), ('8-K', '2026-12-14', '5.02'),
                           ('8-K', '2026-12-13', '5.020'), ('8-K', '2026-12-13', '5.02'),
                           ('8-K', '2026-12-12', '5.02'))
        opener, waits, _ = self.run_script([body, io.BytesIO(b'CEOs'), io.BytesIO(
            b'Chief&nbsp;<b>Executive</b> Officer'), error(404)])
        self.assertEqual(waits, [0.2] * 3)
        calls = opener.call_args_list
        self.assertEqual(calls[0].args[0].full_url, 'https://data.sec.gov/submissions/CIK0000320193.json')
        for call in calls:
            self.assertEqual(call.kwargs, {'timeout': 30})
            self.assertEqual(call.args[0].get_header('User-agent'), 'HuginnMuninn/1.0 ' + CONTACT)
        payload = json.loads(self.path.read_text())
        self.assertEqual(payload['fetched_at'], NOW.isoformat())
        self.assertEqual(payload['source'], 'data.sec.gov submissions')
        hits = payload['filings']
        self.assertEqual([h['mentions_ceo'] for h in hits], [True, None, False])
        link = 'https://www.sec.gov/Archives/edgar/data/320193/000032019326000000/report.htm'
        self.assertEqual(calls[1].args[0].full_url, link)
        self.assertEqual(hits[-1], dict(company='Apple', ticker='AAPL', cik=320193,
                         filing_date='2026-12-11', accepted='2026-12-11T12:00:00Z',
                         accession='0000320193-26-000000', items='9.01, 5.02',
                         url=link, mentions_ceo=False))
        self.assertTrue(sec.mentions_ceo('The co-CeO.'))
        self.assertFalse(sec.mentions_ceo('<a title="CEO">CFO</a>'))

    def test_partial_success_empty_list_and_reflected_contact(self):
        responses = [submissions(), submissions(), OSError(CONTACT),
                     submissions(('8-K', '2026-12-13', '5.02'), ticker='C', name=CONTACT)]
        self.run_script(responses, dict(APPLE, AMD=2488, BA=12927, C=831001))
        payload = json.loads(self.path.read_text())
        self.assertEqual(payload['companies_checked'], 1)
        self.assertEqual(payload['companies_failed'], ['BA', 'C'])
        self.assertEqual(payload['mismatches'], ['AMD'])
        self.assertEqual(payload['filings'], [])

    def test_skip_and_total_failure_keep_old_file(self):
        self.path.parent.mkdir()
        self.path.write_text('old')
        opener, _, message = self.run_script([], contact='')
        opener.assert_not_called()
        self.assertEqual(message, 'skipped: EDGAR_CONTACT not set')
        oversized = submissions().getvalue().ljust(sec.JSON_LIMIT + 1)
        for failure in (error(302), error(403), TimeoutError(CONTACT), io.BytesIO(b'{}'),
                        io.BytesIO(b'{} invalid'), io.BytesIO(oversized)):
            opener, waits, _ = self.run_script([failure])
            self.assertEqual(opener.call_count, 1)
            self.assertEqual(waits, [])
        self.assertEqual(self.path.read_text(), 'old')

    def test_quoted_contact_and_short_document(self):
        contact = f'"Ops" <{CONTACT}>'
        row = ('8-K', '2026-12-13', '5.02')
        self.run_script([submissions(row, name='Agent ' + contact)], contact=contact)
        self.assertFalse(self.path.exists())
        partial = io.BytesIO(b'Officer')
        partial.headers = {'Content-Length': '200'}
        self.run_script([submissions(row), partial])
        self.assertIsNone(json.loads(self.path.read_text())['filings'][0]['mentions_ceo'])

    def test_retry_once_and_document_cap(self):
        opener, waits, _ = self.run_script([error(429), submissions(('8-K', '2026-12-13', '5.02')),
                                            error(503), io.BytesIO(b'CEO' + b' ' * 2_000_000)])
        self.assertEqual(waits, [5, 0.2, 5])
        self.assertIsNone(json.loads(self.path.read_text())['filings'][0]['mentions_ceo'])
        opener, waits, _ = self.run_script([error(500), error(500)])
        self.assertEqual(opener.call_count, 2)
        self.assertEqual(waits, [5])

    def test_transport_rejects_unsafe_urls_and_sanitizes_tracebacks(self):
        opener = Mock(side_effect=[error(403), OSError(CONTACT)])
        client = sec._Client(CONTACT, opener, lambda _: None)
        for target in ('http://www.sec.gov/', 'https://elsewhere.invalid/', 'https://x@data.sec.gov'):
            with self.assertRaises(ValueError):
                client.get(target, 100)
        opener.assert_not_called()
        for expected in ('data.sec.gov 403', 'data.sec.gov'):
            try:
                client.get('https://data.sec.gov/', 100)
            except OSError as exc:
                self.assertEqual(str(exc), expected)
                self.assertNotIn(CONTACT, traceback.format_exc())
            else:
                self.fail('expected a sanitized error')
