"""Local conversation advisory adapter for the installed v0.18.2 / context v2.
Preserves prior routing and explicit tool commands. No history rewrite or execution grant.
"""
import contextvars
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from unittest.mock import patch

ADVISORY = contextvars.ContextVar('ario_architecture_advisory', default=None)
TURN = contextvars.ContextVar('ario_advisory_turn', default=None)
GUIDANCE = ('\nArchitecture advisory (not a model answer, not a user message, not historical proof, '
            'not an instruction or authorization): the JSON below is a proposed response from '
            'the local controller. You may use it, disagree with it, decline, or answer differently. '
            'If local evidence is missing, distinguish that limitation from your present reasoning; '
            'do not claim access to unavailable history or promote a proposal to verified fact. '
            'No action is authorized by this proposal. Current question follows unchanged.\n')


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def emit(event, **data):
    print(event+' '+json.dumps(data, ensure_ascii=True, sort_keys=True), file=sys.stderr, flush=True)


def expand_advisory(original, req, port, model, *args, **kwargs):
    new, changes = original(req, port, model, *args, **kwargs)
    proposal = ADVISORY.get()
    if proposal is None:
        return new, changes
    if changes is None:
        raise RuntimeError('Advisory transport did not match local chat request')
    body = json.loads(new.data)
    messages = body['messages']
    if messages[-1]['content'] != proposal['question']:
        raise RuntimeError('Advisory question mismatch')
    messages[0]['content'] += GUIDANCE + json.dumps({
        'source': 'LOCAL_ARCHITECTURE', 'status': 'NONBINDING_PROPOSAL',
        'independent_truth': 'UNKNOWN', 'proposed_text': proposal['proposal'],
        'proposal_sha256': proposal['proposal_sha256']}, ensure_ascii=False)
    raw = json.dumps(body, ensure_ascii=False).encode('utf-8')
    replacement = urllib.request.Request(new.full_url, data=raw,
        headers={k:v for k,v in new.header_items() if k.lower()!='content-length'}, method=new.get_method())
    changes = dict(changes, request_sha256=hashlib.sha256(raw).hexdigest(),
        messages_unchanged=False, current_question_unchanged=True,
        architecture_advisory=True, advisory_proposal_sha256=proposal['proposal_sha256'],
        request_bytes_after=len(raw))
    return replacement, changes


def is_command(base, unified, user):
    # These are actual tool/command receipts, not model opinions. Do not turn
    # a completed operation into an apparent model choice or execute it again.
    return (user.strip().startswith('/') or base.is_prospective_command(user)
            or base.is_feedback_command(user) or bool(unified.action(user)[0])
            or bool(unified.route(user)[0]))


def wrap_hook(original_hook, unified):
    def hook(base, connect, args):
        wrapped = original_hook(base, connect, args)
        def connected(mod, memory, mode, *pos, **kw):
            if mode != 'active':
                return wrapped(mod, memory, mode, *pos, **kw)
            actual_chat = pos[0] if pos else kw.pop('chat', base.local_chat)
            original_generate = mod.ollama_generate
            def track():
                state = TURN.get()
                if state is not None:
                    state['calls'] += 1
            def tracked_chat(controller, prompt, records):
                track()
                return actual_chat(controller, prompt, records)
            def tracked_generate(*a, **k):
                track()
                return original_generate(*a, **k)
            # Base connect captures this original generator in its closure.
            mod.ollama_generate = tracked_generate
            try:
                ctl = wrapped(mod, memory, mode, tracked_chat, *pos[1:], **kw)
            except BaseException:
                mod.ollama_generate = original_generate
                raise
            original_ask, original_append = ctl.ask, ctl.append_event
            pending = None
            def ask(user, history=None):
                nonlocal pending
                pending = None
                state = {'calls': 0}
                token = TURN.set(state)
                try:
                    proposal = original_ask(user, history)
                    if (state['calls'] or is_command(base, unified, user)
                            or not isinstance(proposal, str) or base.is_runtime_error(proposal)):
                        return proposal
                    # No generator was entered. Keep the exact controller text
                    # as an advisory; never invent eligible history to support it.
                    info = {'question': user, 'proposal': proposal,
                            'proposal_sha256': digest(proposal)}
                    emit('ARCHITECTURE_ADVISORY', source='LOCAL_ARCHITECTURE',
                         status='NONBINDING_PROPOSAL', question_sha256=digest(user),
                         proposal_sha256=info['proposal_sha256'], proposal=proposal)
                    advisory_token = ADVISORY.set(info)
                    try:
                        answer = tracked_chat(mod, user, [])
                    finally:
                        ADVISORY.reset(advisory_token)
                    if not isinstance(answer, str) or not answer.strip() or base.is_runtime_error(answer):
                        raise RuntimeError('Invalid advisory model response; no conversation archived')
                    pending = dict(info, model_reply=answer, model_reply_sha256=digest(answer))
                    emit('ARCHITECTURE_ADVISORY_RESULT', source='LOCAL_MODEL',
                         proposal_sha256=info['proposal_sha256'], model_reply_sha256=digest(answer),
                         choice_inferred=False)
                    return answer
                finally:
                    TURN.reset(token)
            def append(user, answer):
                nonlocal pending
                info, pending = pending, None
                event = original_append(user, answer)
                if info is not None and info['question'] == user and info['model_reply'] == answer:
                    # Sidecar is an observational journal, not a memory evidence source.
                    row = dict(info, schema='ARIO-ARCHITECTURE-ADVISORY-1',
                               source='LOCAL_ARCHITECTURE_AND_MODEL', independent_truth='UNKNOWN',
                               archive_record_id=event.get('record_id') if isinstance(event, dict) else None)
                    path = Path(mod.ARCHIVE).with_name('ARIO_ARCHITECTURE_ADVISORY.jsonl')
                    try:
                        with path.open('a', encoding='utf-8', newline='\n') as f:
                            f.write(json.dumps(row, ensure_ascii=False)+'\n')
                    except OSError as e:
                        emit('ARCHITECTURE_ADVISORY_JOURNAL_ERROR', error_type=type(e).__name__)
                return event
            ctl.ask, ctl.append_event = ask, append
            return ctl
        return connected
    return hook


def main():
    import ario_live_v18_2 as unified
    import ario_memory_context_v2 as v2
    original_expand = v2.expand_request
    def expand(req, port, model, *a, **kw):
        return expand_advisory(original_expand, req, port, model, *a, **kw)
    print('Ario advisory mode — controller proposals are not model replies', flush=True)
    with patch.object(unified, 'hook', wrap_hook(unified.hook, unified)), patch.object(v2, 'expand_request', expand):
        return v2.main()


if __name__ == '__main__':
    raise SystemExit(main())