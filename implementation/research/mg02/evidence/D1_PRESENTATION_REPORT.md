# D1 presentation diagnostic — completed (2026-12-30)

Exact candidate 18ab9aac29e5833c9978f6dc81bb22ca0dee1b1b, same pinned native main and verified 7B CPU. Pre-registration #628 comment 8229187370. Two fresh paired families, both order neutral then original (registered random draw; not counterbalanced), zero cached prompt tokens. Exact native request SHA identical within each pair; actual user message, output schema and other settings exactly equal. Only system example replaced with neutral format reference. Both neutral arms were 93 prompt tokens shorter. All four complete actual model STOPs accepted; no execution/ledger mutations.

| family | form | prompt/output tokens | raw evidence/cost/impact | native decision context | choice |
|---|---|---|---|---|---|
| valves | original | 2743/149 | UNKNOWN/UNKNOWN/UNKNOWN | VALIDATED_REPORTED | STOP |
| valves | neutral | 2650/156 | INCOMPLETE/LOW/LOW | UNRESOLVED, missing trigger | STOP |
| shipment | original | 2737/149 | UNKNOWN/UNKNOWN/UNKNOWN | VALIDATED_REPORTED | STOP |
| shipment | neutral | 2644/164 | INCOMPLETE/LOW/LOW | UNRESOLVED, missing trigger | STOP |

Total 10,774 input, 618 output tokens; 1448.06 s aggregate inference. Original raw response SHA matches the initial repeated response; neutral arms differ, report topic-specific incomplete evidence and reversible low-risk review, but recommendation remains null and no reconsideration trigger. In both matched pairs, prompt-presentation intervention changed stated evaluation while not changing action; no observed directional choice improvement. Native unresolved status must not be interpreted as validated reasoning, nor is an explicit STOP by itself a wrong decision. Neutralization changes length and example content, so no isolation of semantics. No model output rewriting or selection forcing. The source stimuli remained byte-identical. No historical outcome to support memory ablation. D2 independently addresses research adapter schema-order confound discovered from actual request and response; main production Qwen transport does not sort keys.

Exact wire/model outputs, choice records, source fixtures, score and server log archived in D1-presentation.zip; 47 member manifest hashes independently checked; ZIP SHA256 8cd15331d5514da2e7a4d5699879f61ce326bfbdbd5aa46e318c9c34dfb8c886.
