import json
from test_mechanism import setup,events
from mechanism_revision import validate
from predictive_revision import prepare as mass_prepare
if __name__=="__main__":
    p=setup()
    print(json.dumps({"mass_only":setup(method=mass_prepare),
                      "search":p["record"]["mechanism_search"],
                      "selected_edit":p["record"]["edit"],
                      "training_scores":p["record"]["training_scores"],
                      "fresh_positive":validate(p,p["sha256"],events((1,1,1,1),"v")),
                      "fresh_negative":validate(p,p["sha256"],events((0,0,0,0),"v"))},
                     indent=2,sort_keys=True))
