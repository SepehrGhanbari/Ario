import json
from test_unknown_variable_v29 import dataset
from unknown_variable_v29 import prepare, evaluate

train = dataset("synthetic-training", "train")
plan = prepare(train)
holdout = dataset("synthetic-holdout", "holdout")
result = evaluate(plan, plan["sha256"], holdout)
print(json.dumps({"plan": plan, "holdout_result": result}, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
