"""Recent SEC item 5.02 filings for the companies in the CEO brief."""

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone

from .ingest.client import ALLOWLIST
from .ingest.feeds import _NoRedirect, strip_html

# SEC company_tickers.json, checked 13 December 2026.
CIKS = {
    'AAPL': 320193, 'ABNB': 1559720, 'AMD': 2488, 'AMZN': 1018724, 'AVGO': 1730168,
    'BA': 12927, 'BAC': 70858, 'BBY': 764478, 'BRK-B': 1067983, 'C': 831001,
    'CMCSA': 1166691, 'COST': 909832, 'CRM': 1108524, 'CSCO': 858877, 'CVX': 93410,
    'DIS': 1744489, 'EFX': 33185, 'F': 37996, 'GE': 40545, 'GM': 1467858,
    'GOOGL': 1652044, 'GS': 886982, 'HD': 354950, 'HPQ': 47217, 'IBM': 51143,
    'INTC': 50863, 'JNJ': 200406, 'JPM': 19617, 'KO': 21344, 'KR': 56873,
    'LMT': 936468, 'LULU': 1397187, 'MA': 1141391, 'MCD': 63908, 'MRK': 310158,
    'MS': 895421, 'MSFT': 789019, 'META': 1326801, 'NFLX': 1065280, 'NKE': 320187,
    'NVDA': 1045810, 'ORCL': 1341439, 'PEP': 77476, 'PFE': 78003, 'PG': 80424,
    'PYPL': 1633917, 'QCOM': 804328, 'SBUX': 829224, 'T': 732717, 'TGT': 27419,
    'TSLA': 1318605, 'UBER': 1543151, 'UNH': 731766, 'V': 1403161, 'VZ': 732712,
    'WFC': 72971, 'WMT': 104169, 'WYNN': 1174922, 'XOM': 2115436,
}
# JPMorgan's and Morgan Stanley's submission files are larger than 3 MB
# (thousands of prospectus filings); both failed every day until 19 December.
JSON_LIMIT = 30_000_000
DOCUMENT_LIMIT = 2_000_000


class _Client:
    """One request schedule shared by submissions and documents."""

    def __init__(self, contact, opener, sleep):
        self.agent = f'HuginnMuninn/1.0 {contact}'
        self.open = opener or urllib.request.build_opener(_NoRedirect).open
        self.sleep = sleep
        self.started = False

    def get(self, target, limit):
        parts = urllib.parse.urlsplit(target)
        if parts.scheme != 'https' or parts.netloc not in ALLOWLIST:
            raise ValueError('not allowlisted')
        request = urllib.request.Request(target, headers={'User-Agent': self.agent})
        if self.started:
            self.sleep(0.2)
        self.started = True
        for attempt in range(2):
            try:
                with self.open(request, timeout=30) as response:
                    body = response.read(limit + 1)
                    size = getattr(response, 'headers', {}).get('Content-Length')
                    if not body or len(body) > limit or (size is not None and len(body) != int(size)):
                        raise ValueError
                    return body
            except urllib.error.HTTPError as err:
                status = err.code
                err.close()
                if not attempt and (status == 429 or 500 <= status < 600):
                    self.sleep(5)
                    continue
                raise OSError(f'{parts.hostname} {status}') from None
            except Exception:
                # Even the exception message can contain the request headers.
                raise OSError(parts.hostname) from None


def mentions_ceo(document):
    text = strip_html(document)
    return bool(re.search(r'\b(?:chief executive officer|ceo)\b', text, re.I))


def recent_filings(data, ticker, cik, today):
    recent = data['filings']['recent']
    keys = ('form', 'filingDate', 'items', 'acceptanceDateTime', 'accessionNumber', 'primaryDocument')
    columns = [recent[key] for key in keys]
    if not all(isinstance(col, list) for col in columns):
        raise ValueError('invalid submissions')
    hits = []
    for form, filed, items, accepted, accession, document in zip(*columns, strict=True):
        if form != '8-K' or '5.02' not in (item.strip() for item in items.split(',')):
            continue
        if not 0 <= (today - date.fromisoformat(filed)).days < 3:
            continue
        number = accession.replace('-', '')
        if not isinstance(accepted, str) or not isinstance(data['name'], str):
            raise ValueError('invalid filing metadata')
        if not re.fullmatch(r'[0-9]+', number) or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*', document):
            raise ValueError('invalid filing path')
        hits.append(dict(ticker=ticker, company=data['name'], cik=cik, filing_date=filed,
                         accepted=accepted, accession=accession, items=items,
                         url=f'https://www.sec.gov/Archives/edgar/data/{cik}/{number}/{document}'))
    return hits


def fetch(today, contact, *, ciks=CIKS, opener=None, sleep=time.sleep, clock=None):
    client = _Client(contact, opener, sleep)
    filings, failed, mismatches = [], [], []
    for ticker, cik in ciks.items():
        try:
            body = client.get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json', JSON_LIMIT)
            data = json.loads(body)
            if not isinstance(data['tickers'], list):
                raise ValueError('invalid ticker list')
            if ticker not in data['tickers']:
                mismatches.append(ticker)
                continue
            hits = recent_filings(data, ticker, cik, today)
            # Never copy a reflected User-Agent into the public file.
            if any(contact.lower() in value.lower() for hit in hits for value in hit.values() if isinstance(value, str)):
                raise ValueError('reflected contact')
        except Exception:
            failed.append(ticker)
            continue
        for hit in hits:
            try:
                doc = client.get(hit['url'], DOCUMENT_LIMIT)
                hit['mentions_ceo'] = mentions_ceo(doc.decode('utf-8', errors='replace'))
            except OSError:
                hit['mentions_ceo'] = None
        filings.extend(hits)
    filings.sort(key=lambda f: (f['filing_date'], f['accepted']), reverse=True)
    now = clock() if clock else datetime.now(timezone.utc)
    return dict(fetched_at=now.isoformat(timespec='seconds'), source='data.sec.gov submissions',
                companies_checked=len(ciks) - len(failed) - len(mismatches),
                companies_failed=failed, mismatches=mismatches, filings=filings)


def write(path, payload):
    if payload['companies_checked'] or payload['mismatches']:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding='utf-8')
