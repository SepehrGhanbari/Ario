# Independent reviewer invitation — Issue #208 v0.9

Status: AWAITING_EXTERNAL_CASES. Do not count the smoke tests as an independent benchmark.

Freeze the exact engine commit before generating cases. Use a separate reviewer
who did not author these cases or the engine, and do not disclose private answer
keys to the engine operator before the terminal receipts are recorded.
An AI reviewer using another session/model can provide externally authored
cases, but that alone is not proof of independent human validation.

Please supply at least 24 binary response-type worlds (X,Y(0),Y(1)), with
positive mass in both factual X groups. Use arbitrary rational probabilities,
not just the previous grid; include weak/negative effects, threshold ties,
out-of-grammar models, restricted budgets, and varied observed associations.
Do not select cases after seeing the policy's output. Keep a complete roster
and publish every result, including failures. No personal or real patient data.

## Public case (exact JSON fields)

    {
      "schema":"ARIO_208_BLIND_V1",
      "case_id":"opaque-reviewer-id",
      "observed":{"00":"1/2","01":"0","10":"0","11":"1/2"},
      "cost_budget":"3/32",
      "harm_budget":2,
      "commitment":"64 lowercase hex digits"
    }

Observation key is factual X,Y. Rational strings are reduced (0, 1, 1/2).
Budget 0..3/32; harm integer 0..2. Threshold fixed at 3/8. Requests x0
and x1 return exact P(Y=1|do(X=0 or 1)); cost 1/32 and 1/16 respectively,
harm 1 each. No repeated exact query or actual intervention.

## Private key (keep outside engine)

    {
      "schema":"ARIO_208_BLIND_V1",
      "case_id":"opaque-reviewer-id",
      "public_digest":"SHA256 of public object excluding commitment",
      "salt":"64 lowercase hex digits, random from secrets.token_hex(32)",
      "response_types":{"000":"1/2","001":"0","010":"0","011":"0",
                        "100":"0","101":"1/2","110":"0","111":"0"}
    }

Response-type key is X,Y0,Y1, all eight present. Mass sums to one,
factual Y=Y(X) agrees with public observations. Compute public_digest
and then commitment with cli.py commit on the corresponding JSON object.
Canonicalization: UTF-8 ASCII JSON, keys sorted, no whitespace, ensure_ascii
true, no NaN. Publish public cases and commitments, not the secret key.
Freeze roster, budgets and evaluator version before running.

## Exchange

Start each method with a separate transcript file containing [].
Run python -B cli.py step case.json METHOD transcript.json
for each of integrated, bounds_only, fixed_two, association.
For QUERY, reviewer returns only the requested exact mean. Append
{"query":"x0","p_y1":"1/4"} (example) to that method's transcript.
Repeat until TERMINAL. Retain the full returned receipt object for each
method. A receipt contains its SHA256 digest, public case binding, all
measurements and terminal preference. The operator sends all four
receipts to the reviewer before answer disclosure. Reviewer records
receipt digests and order in an external dated record. Do not send one
method's transcript to another method. No tuning between cases.

After all receipts are frozen, reveal keys and score:
    python -B cli.py score case.json key.json receipts.json
where receipts.json is an array of the four complete terminal receipt
objects. Score each case, then:
    python -B cli.py aggregate score1.json score2.json ...
Publish all public cases, keys, receipts, scores and original roster.
The scorer verifies the commitment, factual law, requested means,
policy replay, budget and trace. It cannot authenticate reviewer
independence or prove receipt timing; those require external evidence.

## Preregistered interpretation

Report strict wrong/correct decisions, unresolved, coverage (not assessed
for association), experiment counts, cost, harm, and net regret. The
simple bounds-only policy remains default unless integrated has zero
strict errors and coverage failures, no additional unresolved decisions,
strictly lower average net regret, no greater mean cost/harm. Always
report association and fixed baselines even if they win a metric.
This conservative selection rule is a benchmark rule, not a runtime
action policy or universal superiority claim. The exact oracle is an
idealization; stochastic external evaluation remains a separate task.
