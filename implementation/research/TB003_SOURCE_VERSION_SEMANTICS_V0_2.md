# TB-003 source-version interpretation v0.2

Addresses the semantic question in #129 and the already reproduced observations in #197; does not reinterpret historical TB-003 v0.1 results. The original evaluator and fixtures are unchanged.

Decision: opt-in immutable-version identity, not merely a mutable source name. Eligible LAB SOURCE aliases share outgoing ancestry in a canonical quotient graph. A reachable cycle in this quotient yields UNKNOWN; disconnected cycles do not affect the nominated witnesses. Known common ancestry is not inferred from untrusted presented claims. Positive separation retains the legacy completeness and custody preconditions. Traversal is bounded by the validated v0.1 graph size; it visits each canonical vertex and edge at most once per witness. Both the original report and new profile-specific finding are returned, so consumers must explicitly select the interpretation. No external identity or evidence authentication is claimed.

Acceptance: distributed alias ancestry, quotient cycle, benign alias, untrusted claims, incomplete coverage, compromised controller, and ordering invariance. Existing v0.1 tests remain unchanged. This is a bounded synthetic candidate; not an operational authority, independent holdout, or production evidence admission. Snapshot-final custody (#199) and independent incidents (#178) remain separate.
