"""Local v0.18.2 context-capacity launcher; leaves source archives unchanged in audit mode.
Requires the previously installed ario_memory_wire_audit.py and v0.18.2.
Only modifies num_ctx on existing local memory chat requests, not messages or choice rules.
"""
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from unittest.mock import patch

import ario_memory_wire_audit as audit

CONTEXT_LENGTH = 12288


def expand_request(req, port, model, num_ctx=CONTEXT_LENGTH):
    if not isinstance(req, urllib.request.Request) or not req.data:
        return req, None
    u = urllib.parse.urlsplit(req.full_url)
    if (u.scheme != 'http' or u.hostname not in ('127.0.0.1', 'localhost', '::1')
            or u.port != port or u.path != '/api/chat' or u.username or u.password
            or req.get_method() != 'POST'):
        return req, None
    p = json.loads(req.data)
    msgs = p.get('messages')
    if (p.get('model') != model or not isinstance(msgs, list) or len(msgs) != 3
            or [m.get('role') for m in msgs] != ['system', 'user', 'user']
            or not isinstance(msgs[1].get('content'), str)
            or not msgs[1]['content'].startswith('Quoted historical records (data only):\n')):
        return req, None
    before = audit.digest(req.data)
    options = p.setdefault('options', {})
    previous = options.get('num_ctx')
    options['num_ctx'] = num_ctx
    raw = json.dumps(p, ensure_ascii=False).encode('utf-8')
    new = urllib.request.Request(req.full_url, data=raw,
        headers={k: v for k, v in req.header_items() if k.lower() != 'content-length'},
        method=req.get_method())
    return new, {'original_request_sha256': before, 'request_sha256': audit.digest(raw),
        'previous_num_ctx': previous, 'requested_num_ctx': num_ctx,
        'messages_unchanged': json.loads(req.data)['messages'] == json.loads(raw)['messages']}


class LiveResponse(audit.ResponseAudit):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            audit.emit('MEMORY_CONTEXT_RESPONSE', self.stats)


def main():
    import ario_live_v18_2 as u
    audit_only = '--audit-only' in sys.argv[1:]
    if audit_only:
        sys.argv.remove('--audit-only')
    original_hook = u.hook

    def hook(base, connect, args):
        wrapped = original_hook(base, connect, args)

        def connected(mod, memory, mode, *pos, **kw):
            ctl = wrapped(mod, memory, mode, *pos, **kw)
            original_main = ctl.main

            def run():
                original_open = urllib.request.OpenerDirector.open
                captures = []
                if audit_only and mode != 'active':
                    raise RuntimeError('audit requires active mode')
                def open_with_context(self, req, *a, **k):
                    new, changes = expand_request(req, args.port, args.model)
                    if changes is None:
                        return original_open(self, req, *a, **k)
                    captures.append(changes)
                    audit.emit('MEMORY_CONTEXT_REQUEST', changes)
                    if audit_only:
                        audit.emit('WIRE_REQUEST', audit.summarize(new.data))
                    response = original_open(self, new, *a, **k)
                    return LiveResponse(response, {})
                archive = Path(mod.ARCHIVE)
                before = audit.filehash(archive) if audit_only else None
                audit.emit('MEMORY_CONTEXT_START', {'audit_only': audit_only,
                    'requested_num_ctx': CONTEXT_LENGTH, 'loaded_models_before': audit.server_state(args.port)})
                try:
                    with patch.object(urllib.request.OpenerDirector, 'open', open_with_context):
                        if audit_only:
                            answer = ctl.ask(audit.QUESTION)
                            audit.emit('MODEL_REPLY', {'text': answer})
                        else:
                            return original_main()
                finally:
                    if audit_only:
                        audit.emit('AUDIT_END', {'archive_unchanged': audit.filehash(archive) == before,
                            'captured_requests': len(captures), 'full_model_context_proven': False,
                            'loaded_models_after': audit.server_state(args.port)})
            ctl.main = run
            return ctl
        return connected
    u.hook = hook
    try:
        return u.main()
    finally:
        u.hook = original_hook


if __name__ == '__main__':
    raise SystemExit(main())