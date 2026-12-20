"""Starter for the private hosted app (PLAN item 9).

A copy of this file is `streamlit_app.py` in the private repo
`huginn-muninn-private`, next to `requirements.txt` and `private/holdings.csv`.
Streamlit Community Cloud runs it. It downloads the public repo as a zip,
fetches it again when the copy is over an hour old, and runs the public page
with the private holdings file. Standard library only.
"""

import io
import os
import runpy
import shutil
import sys
import tempfile
import time
import urllib.request
import uuid
import zipfile
from pathlib import Path

SOURCE = 'https://codeload.github.com/Kaiju77/huginn-muninn/zip/refs/heads/main'
MAX_AGE = 3600            # seconds before the public copy is fetched again
MAX_BYTES = 200_000_000   # refuse a larger download
MAX_UNPACKED = 1_000_000_000  # refuse a zip that unpacks larger than this
RETRY = 300               # after a failed update, wait this long before trying again
HERE = Path(__file__).resolve().parent
CACHE = Path(tempfile.gettempdir()).resolve() / 'huginn-muninn-public'
PAGE = Path('app') / 'streamlit_app.py'


def download(source=None, timeout=60):
    """The public repo as zip bytes; HM_SOURCE_ZIP (a local file) is for tests."""
    local = os.environ.get('HM_SOURCE_ZIP')
    if local:
        return Path(local).read_bytes()
    with urllib.request.urlopen(source or SOURCE, timeout=timeout) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('download too large')
    return data


def unpack(data, cache):
    """Unpack into a new folder under cache and return it. Refuses unsafe paths."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        tops = set()
        for name in names:
            parts = Path(name.replace('\\', '/')).parts
            if not parts or name.startswith(('/', '\\')) or '..' in parts or ':' in parts[0]:
                raise ValueError(f'unsafe path in zip: {name!r}')
            tops.add(parts[0])
        if len(tops) != 1:
            raise ValueError('zip must hold exactly one top folder')
        if sum(info.file_size for info in archive.infolist()) > MAX_UNPACKED:
            raise ValueError('zip unpacks too large')
        cache.mkdir(parents=True, exist_ok=True)
        folder = cache / f'{time.time_ns()}-{uuid.uuid4().hex[:8]}'
        archive.extractall(folder)
    root = (folder / tops.pop()).resolve()
    if not (root / PAGE).is_file():
        shutil.rmtree(folder, ignore_errors=True)
        raise ValueError(f'zip has no {PAGE.as_posix()}')
    return root


def current(cache):
    """(root, fetched_at) of the copy in use, or (None, 0)."""
    try:
        text = (cache / 'current').read_text(encoding='utf-8').split('\n')
        root = Path(text[0])
        fetched = float(text[1])
    except (OSError, ValueError, IndexError):
        return None, 0.0
    if not (root / PAGE).is_file():
        return None, 0.0
    return root, fetched


def point_to(cache, root, now):
    """Switch to a new copy; the write is atomic so other sessions never see half a file."""
    temporary = cache / f'current.{uuid.uuid4().hex}'
    temporary.write_text(f'{root}\n{now}\n', encoding='utf-8')
    os.replace(temporary, cache / 'current')


def last_failure(cache):
    """(time, note) of the last failed update, or (0, None)."""
    try:
        when, note = (cache / 'failed').read_text(encoding='utf-8').split('\n', 1)
        return float(when), note.strip()
    except (OSError, ValueError):
        return 0.0, None


def record_failure(cache, now, note):
    temporary = cache / f'failed.{uuid.uuid4().hex}'
    temporary.write_text(f'{now}\n{note}\n', encoding='utf-8')
    os.replace(temporary, cache / 'failed')


def tidy(cache, keep, now, grace=2 * MAX_AGE):
    """Remove old copies other sessions are unlikely to still be reading."""
    for folder in cache.iterdir():
        if folder.is_dir() and folder != keep.parent:
            try:
                if now - folder.stat().st_mtime > grace:
                    shutil.rmtree(folder, ignore_errors=True)
            except OSError:
                pass


def ensure(cache=CACHE, fetch=download, now=None, max_age=MAX_AGE):
    """(root, error): a fresh copy when possible, else the last one with the error."""
    now = time.time() if now is None else now
    root, fetched = current(cache)
    if root is not None and now - fetched < max_age:
        return root, None
    failed_at, note = last_failure(cache)
    if root is not None and now - failed_at < RETRY:
        return root, note  # do not make every click wait for a slow or dead network
    try:
        new_root = unpack(fetch(), cache)
    except Exception as error:  # network, bad zip: keep what we have
        if root is None:
            raise
        note = (f'Could not update from the public repo ({type(error).__name__}); showing the copy from '
                f'{time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(fetched))}.')
        record_failure(cache, now, note)
        return root, note
    point_to(cache, new_root, now)
    try:
        (cache / 'failed').unlink()
    except OSError:
        pass
    tidy(cache, new_root, now)
    return new_root, None


def forget_old_code(root, cache=CACHE):
    """Drop modules and import paths from earlier copies so new code is used."""
    root = str(root)
    cache = str(cache)
    for name, module in list(sys.modules.items()):
        if name == 'src' or name.startswith('src.'):
            path = getattr(module, '__file__', None) or ''
            if path.startswith(cache) and not path.startswith(root):
                del sys.modules[name]
    sys.path[:] = [p for p in sys.path if not p.startswith(cache) or p == root]


def main():
    try:
        root, error = ensure()
    except Exception as failure:
        import streamlit as st
        st.error(f'Could not fetch the public repo ({type(failure).__name__}). Reload the page in a minute.')
        return
    forget_old_code(root)
    os.environ.setdefault('HM_HOLDINGS_PATH', str(HERE / 'private' / 'holdings.csv'))
    os.environ['HM_HOSTED'] = '1'
    os.environ['HM_HOSTED_NOTE'] = error or ''
    runpy.run_path(str(root / PAGE), run_name='__main__')


if __name__ == '__main__':
    main()
