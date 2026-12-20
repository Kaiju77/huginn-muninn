"""The private hosted app's starter (PLAN item 9)."""

import importlib.util
import io
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('hosted_starter', ROOT / 'hosted' / 'streamlit_app.py')
starter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(starter)


def make_zip(files, top='huginn-muninn-main'):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, text in files.items():
            archive.writestr(f'{top}/{name}' if top else name, text)
    return buffer.getvalue()


GOOD = make_zip({'app/streamlit_app.py': 'print("page")\n', 'data/radar.json': '{}'})


class StarterTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cache = Path(directory.name) / 'cache'
        self.calls = 0

    def fetch(self, data=GOOD):
        def run():
            self.calls += 1
            if isinstance(data, Exception):
                raise data
            return data
        return run

    def test_first_run_unpacks_the_public_copy(self):
        root, error = starter.ensure(self.cache, self.fetch(), now=1000)
        self.assertIsNone(error)
        self.assertEqual(root.name, 'huginn-muninn-main')
        self.assertTrue((root / 'app' / 'streamlit_app.py').is_file())
        self.assertEqual(starter.current(self.cache), (root, 1000.0))

    def test_fetches_again_only_after_an_hour(self):
        first, _ = starter.ensure(self.cache, self.fetch(), now=1000)
        same, _ = starter.ensure(self.cache, self.fetch(), now=1000 + starter.MAX_AGE - 1)
        self.assertEqual((same, self.calls), (first, 1))
        newer, _ = starter.ensure(self.cache, self.fetch(), now=1000 + starter.MAX_AGE)
        self.assertEqual(self.calls, 2)
        self.assertNotEqual(newer, first)
        self.assertTrue((first / 'app').is_dir(), 'a copy other sessions may use is not removed at once')

    def test_old_copies_are_tidied_later(self):
        first, _ = starter.ensure(self.cache, self.fetch(), now=1000)
        import os
        os.utime(first.parent, (0, 0))
        newer, _ = starter.ensure(self.cache, self.fetch(), now=10 ** 10)
        self.assertFalse(first.parent.exists())
        self.assertTrue(newer.is_dir())

    def test_failed_download_keeps_the_last_copy_and_says_so(self):
        first, _ = starter.ensure(self.cache, self.fetch(), now=1000)
        root, error = starter.ensure(self.cache, self.fetch(OSError('offline')), now=10_000)
        self.assertEqual(root, first)
        self.assertIn('Could not update from the public repo (OSError)', error)
        self.assertIn('1970-01-01 00:16 UTC', error)
        # Clicks in the next five minutes do not wait on the network again, and still see the note.
        again, note = starter.ensure(self.cache, self.fetch(), now=10_000 + starter.RETRY - 1)
        self.assertEqual((again, note, self.calls), (first, error, 2))
        # After that it tries again, and a success clears the note.
        newer, note = starter.ensure(self.cache, self.fetch(), now=10_000 + starter.RETRY)
        self.assertEqual((self.calls, note), (3, None))
        self.assertNotEqual(newer, first)
        self.assertEqual(starter.last_failure(self.cache), (0.0, None))

    def test_failed_first_download_raises(self):
        with self.assertRaises(OSError):
            starter.ensure(self.cache, self.fetch(OSError('offline')), now=1000)

    def test_unsafe_or_wrong_zips_are_refused(self):
        bad = [make_zip({'../evil.py': 'x'}, top=''),
               make_zip({'/etc/evil': 'x'}, top=''),
               make_zip({'a/app/streamlit_app.py': 'x', 'b/x': 'y'}, top=''),
               make_zip({'README.md': 'no page'}),
               b'not a zip']
        for data in bad:
            with self.subTest(data=data[:30]):
                with self.assertRaises((ValueError, zipfile.BadZipFile)):
                    starter.ensure(self.cache, self.fetch(data), now=1000)
        self.assertEqual(starter.current(self.cache), (None, 0.0))
        leftovers = [p for p in self.cache.iterdir()] if self.cache.exists() else []
        self.assertEqual([p for p in leftovers if (p / 'huginn-muninn-main').exists()], [])

    def test_zip_that_unpacks_too_large_is_refused(self):
        big = make_zip({'app/streamlit_app.py': 'x', 'big': '0' * 5000})
        with patch.object(starter, 'MAX_UNPACKED', 4000):
            with self.assertRaisesRegex(ValueError, 'too large'):
                starter.ensure(self.cache, self.fetch(big), now=1000)

    def test_broken_pointer_file_means_fetch_again(self):
        self.cache.mkdir()
        (self.cache / 'current').write_text('garbage', encoding='utf-8')
        root, error = starter.ensure(self.cache, self.fetch(), now=1000)
        self.assertIsNone(error)
        self.assertEqual(self.calls, 1)

    def test_local_zip_override_for_checks(self):
        path = self.cache.parent / 'public.zip'
        path.write_bytes(GOOD)
        old = starter.os.environ.get('HM_SOURCE_ZIP')
        starter.os.environ['HM_SOURCE_ZIP'] = str(path)
        try:
            self.assertEqual(starter.download(), GOOD)
        finally:
            if old is None:
                del starter.os.environ['HM_SOURCE_ZIP']
            else:
                starter.os.environ['HM_SOURCE_ZIP'] = old

    def test_forget_old_code_drops_modules_from_earlier_copies(self):
        old_root = str(self.cache / 'old' / 'huginn-muninn-main')
        new_root = str(self.cache / 'new' / 'huginn-muninn-main')
        stale = types.ModuleType('src.stale_test')
        stale.__file__ = old_root + '/src/stale_test.py'
        fresh = types.ModuleType('src.fresh_test')
        fresh.__file__ = new_root + '/src/fresh_test.py'
        sys.modules['src.stale_test'] = stale
        sys.modules['src.fresh_test'] = fresh
        outside = types.ModuleType('src.outside_test')
        outside.__file__ = str(ROOT / 'src' / 'outside_test.py')
        sys.modules['src.outside_test'] = outside
        saved_path = list(sys.path)
        sys.path[:0] = [old_root, new_root]
        try:
            starter.forget_old_code(new_root, self.cache)
            self.assertNotIn('src.stale_test', sys.modules)
            self.assertIs(sys.modules['src.fresh_test'], fresh)
            self.assertIs(sys.modules['src.outside_test'], outside, 'the local checkout is left alone')
            self.assertNotIn(old_root, sys.path)
            self.assertIn(new_root, sys.path)
        finally:
            sys.modules.pop('src.fresh_test', None)
            sys.modules.pop('src.outside_test', None)
            sys.path[:] = saved_path


if __name__ == '__main__':
    unittest.main()
