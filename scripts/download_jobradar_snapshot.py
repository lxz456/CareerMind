"""Download public GitHub assets via the official API, then use upstream validation.

Run with backend/.venv-jobradar/Scripts/python.exe. No credentials are required.
The pinned jobradar updater still validates hashes, SQLite structure and JD links.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.parse import urlsplit, unquote

import httpx
from jobradar import cli, local

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('JOBRADAR_HOME', str(ROOT / 'backend/data/jobradar'))
sys.stdout.reconfigure(encoding='utf-8')
RELEASE = 'https://api.github.com/repos/lijiaqi-AI-Product-Manager/job_radar/releases/tags/data-latest'
CACHE = ROOT / 'backend/data/jobradar-downloads'
CACHE.mkdir(parents=True, exist_ok=True)

with httpx.Client(timeout=45, follow_redirects=True, trust_env=False) as client:
    response = client.get(RELEASE)
    response.raise_for_status()
    release = response.json()
digests = local.snapshot_digests(release)
selected = local.select_text_storage(digests)
assets = {a['name']: a for a in release['assets']}
wanted = [selected.asset_names.get(n, n) for n in ('jobs.db.gz', 'jd_text.db.gz', 'calendar.db.gz')]

def download(name):
    a = assets[name]
    expected = selected[next(k for k in selected if selected.asset_names.get(k, k) == name)].removeprefix('sha256:')
    target = CACHE / name
    if target.is_file() and target.stat().st_size == a['size']:
        if hashlib.file_digest(target.open('rb'), 'sha256').hexdigest() == expected:
            print(f'Cached and verified: {name}', flush=True)
            return name, target
    url = a['url']
    if not url.startswith(RELEASE.split('/releases/')[0] + '/releases/assets/'):
        raise ValueError('Unexpected GitHub asset API URL')
    partial = target.with_suffix(target.suffix + '.part')
    sha = hashlib.sha256()
    received = 0
    milestone = 0
    print(f'Downloading {name}: {a["size"] / 1e6:.1f} MB', flush=True)
    with httpx.Client(timeout=httpx.Timeout(60, connect=15), follow_redirects=True, trust_env=False) as client:
        with client.stream('GET', url + '?download=full', headers={'Accept': 'application/octet-stream'}) as r:
            r.raise_for_status()
            if r.status_code != 200:
                raise ValueError(f'Expected full asset, got HTTP {r.status_code}')
            with partial.open('wb') as out:
                for chunk in r.iter_bytes(1024 * 1024):
                    out.write(chunk); sha.update(chunk); received += len(chunk)
                    if received // (16 * 1024 * 1024) > milestone:
                        milestone = received // (16 * 1024 * 1024)
                        print(f'{name}: {received / 1e6:.1f} MB', flush=True)
    if received != a['size'] or sha.hexdigest() != expected:
        raise ValueError(f'Asset size/hash mismatch: {name}')
    partial.replace(target)
    print(f'SHA256 OK: {name}', flush=True)
    return name, target

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    files = dict(pool.map(download, wanted))

# The official updater installs the exact verified release without re-downloading
# through the network route that failed. These overrides are process-local.
original_fetch = cli._fetch
def verified_local_fetch(client, url, headers, dest_dir, **kwargs):
    name = unquote(urlsplit(url).path.rsplit('/', 1)[-1])
    if name not in files:
        return None
    with tempfile.NamedTemporaryFile(dir=dest_dir, suffix='.part', delete=False) as tmp:
        path = Path(tmp.name)
    shutil.copyfile(files[name], path)
    return path

local.remote_digests = lambda: digests
cli._fetch = verified_local_fetch
cli.cmd_update(argparse.Namespace(jobs_only=False, force=False, mirror='github', keep=1,
                                 no_index=True, prepare_index=False, plain_text=False))
print('Snapshot installed with upstream hash, schema and relationship checks.', flush=True)
