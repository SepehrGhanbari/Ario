# Experimental local memory context adapters

These four local-only adapters were recovered from the Ario Live Memory v0.18.2 continuation.

- ario_memory_wire_audit.py: one-shot loopback request/response audit; does not append to the source archive.
- ario_memory_context.py: bounded context-capacity adjustment for a narrowly matched local /api/chat request.
- ario_memory_context_v2.py: verifies and reassembles complete historical report projections while keeping them labelled as unverified historical data.
- ario_memory_advisory.py: optional nonbinding local architecture advisory; it does not grant execution authority.

They require the corresponding v0.18.2 launcher and its pinned local dependencies. This folder is a source-preservation/research location, not a standalone runnable package. Copying these files into a local runtime or changing the archive path requires a separate exact-version test. Do not commit generated advisory JSONL, wire captures, model replies, private archives, or memory data.