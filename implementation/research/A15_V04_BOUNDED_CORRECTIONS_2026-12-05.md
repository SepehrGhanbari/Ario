# A15 v0.4 — bounded nonce and journal corrections

Research-only candidate, not deployed authorization or independently administered custody. Historical source at `fca3ba513a762969340564310a20e2a562dfc35f` and [original engineering log](https://github.com/SepehrGhanbari/Ario/blob/fca3ba513a762969340564310a20e2a562dfc35f/ENGINEERING_LOG.md) remain intact.

[CodeRabbit source review](https://github.com/SepehrGhanbari/Ario/pull/354#issuecomment-7138395873) identified two predicted faults. Four tests were frozen at `4c957c23400e69b64eef846fe22faf6406dc6e80` before modifying either module. [RED run 47499682719](https://github.com/SepehrGhanbari/Ario/actions/runs/47499682719), job 145610655745: 34 passed, 4 failed. Test 35 accepted an independently fixture-signed array representation of a consumed nonce; test 36 accepted the malformed signed historical record; test 37 accepted a prospective unreadable journal; test 38 returned an apparently valid preview despite capacity overflow.

Corrections:
- Strict 64-character lowercase hex string for nonce, including in nonce namespace and historical signature verification. No coercion. Existing canonical string receipts are unchanged; formerly accepted malformed history fails closed rather than being rewritten.
- Floor reserves UTF-8 bytes before durable intent, using the maximum eligible accepted timestamp length and fixed Ed25519 base64 signature length. This can conservatively refuse a record at a decimal timestamp-width boundary. Exact prospective byte length checked again before replacement; after intent, failures remain pending. Refuse changed journal bytes during the operation.
- Operator checks cumulative prospective UTF-8 bytes for both preview and commit; exact byte limit rechecked before replacement. No truncation, capacity enlargement or automatic recovery. Count and byte bounds are separate. Previously valid history is preserved.

The four frozen tests are unchanged. Existing 34 cases (including expected common-admin rollback RED) are retained. Fresh GREEN CI is pending at publication, not yet asserted.

Remaining: independently authenticated time/key custody, ancestor path races, key-invocation timing after final check, physical power-loss tests, independent administration and recovery; POSIX lab only. #508 Python destination CAS still does not consume this temporal grant; this repair is not execution-chain integration or live enforcement.
