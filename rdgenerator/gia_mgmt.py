"""GIA RD remote-management agent and source-tree selection for generator runs.

Four optional parameters (web form and JSON API use the same names):
  giaMgmt        bool  compile the agent in (Cargo feature gia_mgmt)
  giaMgmtPubkey  str   Ed25519 public key(s), base64, comma-separated; blank = settings default
  sourceRepo     str   owner/repo to build from; blank = rustdesk/rustdesk, or the GIA fork when giaMgmt
  sourceRef      str   branch/tag/sha; blank = tag <version>, or the GIA branch when giaMgmt

They become extra workflow_dispatch inputs (gia_mgmt, gia_mgmt_pubkey, source_repo,
source_ref). When none is set, workflow_inputs() returns {} and the dispatch payload is
exactly what it was before, so workflows on a branch without these inputs keep working.
"""
import base64
import binascii
import re

from django.conf import settings as _settings

# Only these generator workflows declare the new inputs.
PLATFORMS = ('windows', 'linux', 'macos')
DEFAULT_REPO = 'rustdesk/rustdesk'

_REPO_RE = re.compile(r'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$')
_REF_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$')


def _setting(name, default=''):
    return getattr(_settings, name, default) or default


def validate_pubkey(value):
    """Return the cleaned comma-joined key list or raise ValueError."""
    keys = [k.strip() for k in (value or '').split(',') if k.strip()]
    if not keys:
        raise ValueError('A management public key is required when the agent is enabled.')
    for k in keys:
        try:
            raw = base64.b64decode(k, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError(f'Public key {k!r} is not base64.')
        if len(raw) != 32:
            raise ValueError(f'Public key {k!r} must decode to 32 bytes (Ed25519).')
    return ','.join(keys)


def workflow_inputs(params, selfhosted=False):
    """Extra workflow_dispatch inputs for these params, or {} when none were set.

    Raises ValueError with a user-facing message on invalid input.
    """
    on = bool(params.get('giaMgmt'))
    repo = (params.get('sourceRepo') or '').strip()
    ref = (params.get('sourceRef') or '').strip()
    pubkey = (params.get('giaMgmtPubkey') or '').strip()
    if not on and not repo and not ref:
        return {}

    platform = params.get('platform', 'windows')
    if platform not in PLATFORMS:
        raise ValueError(
            f'The management agent and custom source are only wired for {", ".join(PLATFORMS)}, '
            f'not {platform}.')
    if selfhosted and platform == 'windows':
        raise ValueError('The self-hosted Windows workflow does not support a custom source.')

    if on:
        repo = repo or _setting('GIA_MGMT_SOURCE_REPO', 'gshipman223/rustdesk')
        ref = ref or _setting('GIA_MGMT_SOURCE_REF', 'gia-mgmt')
        pubkey = validate_pubkey(pubkey or _setting('GIA_MGMT_PUBKEY'))
    else:
        repo = repo or DEFAULT_REPO
    if not _REPO_RE.match(repo):
        raise ValueError(f'Source repository {repo!r} must look like owner/repo.')
    if ref and (not _REF_RE.match(ref) or '..' in ref):
        raise ValueError(f'Source ref {ref!r} is not a valid branch, tag or commit.')

    inputs = {'source_repo': repo, 'source_ref': ref}
    if on:
        inputs['gia_mgmt'] = 'true'
        inputs['gia_mgmt_pubkey'] = pubkey
    return inputs
