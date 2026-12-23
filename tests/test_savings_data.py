import csv
import io
import os
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from src.huginn_muninn import savings_data as data


def french_zip(text):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('Developed.csv', text.encode('latin-1'))
    return stream.getvalue()


def csv_bytes(rows):
    stream = io.StringIO()
    csv.writer(stream, quoting=csv.QUOTE_ALL).writerows(rows)
    return stream.getvalue().encode()


class SavingsDataTests(unittest.TestCase):
    def test_french_preamble_annual_block_and_missing(self):
        body = french_zip('Preamble é\n,Mkt-RF,SMB,HML,RF\n199101  ,0.77 ,0.53,-0.36,0.68\n'
                          '199102,-99.99,0,0,1\n199103,1,0,0,-99.99\n199104,2,0,0,1\n\n'
                          ' Annual Factors: January-December\n,Mkt-RF,SMB,HML,RF\n1991,10,0,0,1\n')
        found = data.parse_french(body)
        self.assertEqual(set(found), {'1991-01', '1991-04'})
        self.assertAlmostEqual(found['1991-01'], 1.45)
        self.assertEqual(found['1991-04'], 3)
        with patch.object(data, 'MAX_UNPACKED', 10), self.assertRaises(ValueError):
            data.parse_french(body)
        with patch.object(data, 'MAX_BODY_BYTES', 10), self.assertRaises(ValueError):
            data.parse_french(body)

    def test_rates_columns_by_name(self):
        self.assertEqual(data.parse_rates(b'OBS_VALUE;EXTRA;TIME_PERIOD\n4.5;x;1991-01\n'),
                         {'1991-01': 4.5})

    def test_old_cpi_codes_names_annual_and_missing(self):
        body = csv_bytes([['Maaned', 'KpiIndMnd 1990', 'KpiIndMnd 1991'],
                          ['01', '1', ''], ['February', '.', '3'], ['90', '99', '99'],
                          ['Annual average', '99', '99']])
        self.assertEqual(data.parse_old_cpi(body), {'1990-01': 1, '1991-02': 3})

    def test_current_cpi_missing(self):
        body = csv_bytes([['VareTjenesteGrp', 'KpiIndMnd 2000M01', 'KpiIndMnd 2000M02',
                           'KpiIndMnd 2000M03'], ['00', '100', '.', '']])
        self.assertEqual(data.parse_new_cpi(body), {'2000-01': 100})

    def test_join_cpi_and_refusals(self):
        old = {f'2000-{m:02d}': 50 + m for m in range(1, 13)}
        new = {month: value * 2 for month, value in old.items()}
        old['1999-12'] = 49
        self.assertEqual(data.join_cpi(old, new), {'1999-12': 98, **new})
        with self.assertRaisesRegex(ValueError, '12 months'):
            data.join_cpi(old, {'2000-01': 100})
        new['2000-01'] *= 1.03
        with self.assertRaisesRegex(ValueError, '1%'):
            data.join_cpi(old, new)

    def test_fx_month_completion_and_last_daily_value(self):
        history = b'date,value\n1990-12-20,8\n1990-12-01,7\n1991-01-25,9\n'
        self.assertEqual(data.parse_fx(history), {'1990-12': 8})
        self.assertEqual(data.parse_fx(history + b'1991-01-27,10\n'),
                         {'1990-12': 8, '1991-01': 10})
        self.assertEqual(data.parse_fx(history + b'1991-02-01,10\n'),
                         {'1990-12': 8, '1991-01': 9})

    def test_empty_html_and_broken_sources(self):
        for parser in (data.parse_french, data.parse_rates, data.parse_old_cpi, data.parse_new_cpi, data.parse_fx):
            for body in (b'', b'<html>error</html>', b'wrong,header\nwrong,row'):
                with self.subTest(parser=parser.__name__, body=body), self.assertRaises((ValueError, zipfile.BadZipFile)):
                    parser(body)
        with self.assertRaises(ValueError):
            data.parse_french(french_zip(',Mkt-RF,SMB,HML,RF\n199101,broken,0,0,0'))
        with self.assertRaises(ValueError):
            data.parse_new_cpi(csv_bytes([['VareTjenesteGrp', 'KpiIndMnd 2000M01'], ['00', 'NaN']]))

    def test_failed_fetch_keeps_copy_waits_and_broken_download_is_refused(self):
        source = data.SOURCES[1]
        original = b'TIME_PERIOD;OBS_VALUE\n1991-01;4\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / source[1]
            file.write_bytes(original)
            now = time.time()
            os.utime(file, (now - data.DAY - 1, now - data.DAY - 1))
            with patch.object(data, '_fetch', side_effect=OSError('offline')) as fetch:
                result, problem = data._cached(source, root, False, now)
                self.assertEqual(result, {'1991-01': 4})
                self.assertIn('1991-01', problem)
                self.assertEqual(file.read_bytes(), original)
                data._cached(source, root, False, now + 10)
                fetch.assert_called_once()
            with patch.object(data, '_fetch', return_value=b'<html>broken</html>') as fetch:
                data._cached(source, root, False, now + data.HOUR + 10)
                fetch.assert_called_once()
                self.assertEqual(file.read_bytes(), original)
            with patch.object(data, '_fetch', return_value=b'TIME_PERIOD;OBS_VALUE\n1991-01;5\n'):
                os.utime(root / (source[1] + '.failed'), (now - data.HOUR - 1,) * 2)
                result, problem = data._cached(source, root, False, now)
                self.assertEqual(result, {'1991-01': 5})
                self.assertIsNone(problem)
                self.assertNotEqual(file.read_bytes(), original)

    def stale_copy(self, root, body, now, age=None):
        file = root / data.SOURCES[1][1]
        file.write_bytes(body)
        when = now - (data.DAY + 1 if age is None else age)
        os.utime(file, (when, when))
        return file

    def test_folder_that_cannot_be_written_keeps_the_copy_or_the_new_download(self):
        source, now = data.SOURCES[1], time.time()
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(data, '_atomic_write', side_effect=PermissionError('C:/secret/path')):
            root = Path(directory)
            self.stale_copy(root, b'TIME_PERIOD;OBS_VALUE\n1991-01;4\n', now)
            with patch.object(data, '_fetch', side_effect=OSError('offline')):
                result, problem = data._cached(source, root, False, now)
            self.assertEqual(result, {'1991-01': 4})
            self.assertIn('last copy', problem)
            with patch.object(data, '_fetch', return_value=b'TIME_PERIOD;OBS_VALUE\n1991-01;5\n'):
                self.assertEqual(data._cached(source, root, False, now), ({'1991-01': 5}, None))

    def test_unexpected_error_text_is_not_shown(self):
        with patch.object(data, '_cached', side_effect=PermissionError('C:/secret/path')):
            loaded = data.load()
        self.assertIsNone(loaded.series)
        self.assertNotIn('secret', loaded.reason)

    def test_download_with_lost_months_is_refused(self):
        source, now = data.SOURCES[1], time.time()
        full = b'TIME_PERIOD;OBS_VALUE\n1991-01;4\n1991-02;4\n'
        for shorter in (b'1991-01;4\n', b'1991-02;4\n1991-03;4\n'):
            with self.subTest(shorter=shorter), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                file = self.stale_copy(root, full, now)
                with patch.object(data, '_fetch', return_value=b'TIME_PERIOD;OBS_VALUE\n' + shorter):
                    result, problem = data._cached(source, root, False, now)
                self.assertEqual(result, {'1991-01': 4, '1991-02': 4})
                self.assertIsNotNone(problem)
                self.assertEqual(file.read_bytes(), full)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(data, '_fetch', return_value=b'TIME_PERIOD;OBS_VALUE\n2025-12;4\n'), \
                self.assertRaises(ValueError):
            data._cached(source, Path(directory), False, now)

    def test_files_dated_in_the_future_do_not_block_a_fetch(self):
        source, now = data.SOURCES[1], time.time()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.stale_copy(root, b'TIME_PERIOD;OBS_VALUE\n1991-01;4\n', now, age=-30 * data.DAY)
            retry = root / (source[1] + '.failed')
            retry.write_bytes(b'failed')
            os.utime(retry, (now + 30 * data.DAY,) * 2)
            with patch.object(data, '_fetch', return_value=b'TIME_PERIOD;OBS_VALUE\n1991-01;5\n') as fetch:
                self.assertEqual(data._cached(source, root, False, now), ({'1991-01': 5}, None))
            fetch.assert_called_once()

    def test_offline_missing_returns_reason_without_fetching(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {
                'HM_SAVINGS_DIR': directory, 'HM_SAVINGS_OFFLINE': '1'}), patch.object(data, '_fetch') as fetch:
            loaded = data.load()
            self.assertIsNone(loaded.series)
            self.assertIn('French', loaded.reason)
            fetch.assert_not_called()

    def test_private_cache_is_gitignored(self):
        result = subprocess.run(['git', '-c', f'safe.directory={data.ROOT.as_posix()}',
                                 'check-ignore', 'data/private/savings/x'], cwd=data.ROOT,
                                capture_output=True, text=True)
        if result.returncode == 128 and 'not a git repository' in result.stderr:
            self.skipTest('Git metadata is unavailable in this checkout')
        self.assertEqual(result.returncode, 0, result.stderr)
