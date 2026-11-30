import copy
import json
from pathlib import Path
import unittest
from preview import preview, recheck, digest

CASES = json.loads((Path(__file__).parent / "synthetic_cases.json").read_text(encoding="utf-8"))
SUBJECT = {"subject_ref":"SUBJECT-A", "scope":"PERSONALIZATION"}


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.events = copy.deepcopy(CASES[0]["events"])
        self.cache = preview(self.events, **SUBJECT)
        self.withdrawal = copy.deepcopy(CASES[3]["events"][-1])

    def use(self, cache, events, ref="CORR-T2", complete=True, checkpoint=None):
        return recheck(cache, events, **SUBJECT, requested_ref=ref,
                       declared_latest_history_sha256=digest(events) if checkpoint is None else checkpoint,
                       complete_stream=complete)

    def test_original_corpus_retained(self):
        for case in CASES:
            with self.subTest(case=case["case_id"]):
                p = preview(case["events"], **SUBJECT)
                self.assertEqual(p["view"]["future_use"],case["expected_future_use"])

    def test_positive_and_exact_reference(self):
        self.assertEqual(self.use(self.cache,self.events)["future_use"],"CURRENT_REF_ONLY")
        self.assertEqual(self.use(self.cache,self.events,"INTERP-T1")["future_use"],"WITHHOLD")
        self.assertEqual(self.use(self.cache,self.events,complete=False)["future_use"],"WITHHOLD")

    def test_stale_cache_cannot_restore_withdrawal(self):
        new = self.events + [self.withdrawal]
        self.assertEqual(self.use(self.cache,new)["future_use"],"DENY")
        self.assertEqual(self.use(self.cache,self.events,checkpoint=digest(new))["future_use"],"WITHHOLD")
        self.assertEqual(self.use(preview(new,**SUBJECT),new)["future_use"],"DENY")

    def test_correction_requires_fresh_permission(self):
        correction = dict(self.events[2],event_id="C2",target_ref="CORR-T2",ref="CORR-T3")
        new = self.events + [correction]
        p = preview(new,**SUBJECT)
        self.assertEqual(self.use(p,new,"CORR-T3")["future_use"],"WITHHOLD")
        grant = dict(self.events[3],event_id="P2",target_ref="CORR-T3")
        new = new + [grant]
        self.assertEqual(self.use(self.cache,new,"CORR-T3")["future_use"],"WITHHOLD")
        self.assertEqual(self.use(preview(new,**SUBJECT),new,"CORR-T3")["future_use"],"CURRENT_REF_ONLY")
        self.assertEqual(p["view"]["historical_statement_refs"],["STMT-T1"])

    def test_stale_summary_and_replayed_grant_do_not_restore_use(self):
        new = self.events + [self.withdrawal,dict(self.events[1],event_id="I2",ref="LATE")]
        self.assertEqual(self.use(preview(new,**SUBJECT),new)["future_use"],"DENY")
        replayed = new + [self.events[3]]
        self.assertEqual(self.use(preview(replayed,**SUBJECT),replayed)["future_use"],"DENY")
        # A new explicitly declared grant, not a replay, remains reviewable.
        granted = new + [dict(self.events[3],event_id="P2")]
        self.assertEqual(self.use(preview(granted,**SUBJECT),granted)["future_use"],"CURRENT_REF_ONLY")

    def test_reused_interpretation_identity_cannot_inherit_permission(self):
        new = self.events + [dict(self.events[2],event_id="C2",target_ref="CORR-T2",ref="CORR-T2")]
        p = preview(new,**SUBJECT)
        self.assertIn("REUSED_CONTENT_REF",p["view"]["unresolved"])
        self.assertEqual(self.use(p,new)["future_use"],"WITHHOLD")

    def test_forged_cache_and_cross_scope_fail(self):
        fake = copy.deepcopy(self.cache)
        fake["view"]["current_interpretation_ref"]="OTHER"
        self.assertEqual(self.use(fake,self.events)["future_use"],"WITHHOLD")
        other = preview(self.events,subject_ref="SUBJECT-A",scope="OTHER")
        self.assertEqual(self.use(other,self.events)["future_use"],"WITHHOLD")

    def test_no_mutation_or_authority(self):
        old = copy.deepcopy(self.events)
        result = self.use(self.cache,self.events)
        self.assertEqual(self.events,old)
        self.assertEqual(result["authority"],"NONE")
        self.assertEqual(result["identity_authentication"],"NOT_PERFORMED")
        self.assertEqual(result["memory_mutation"],"NONE")
        self.assertEqual(result["retention_decision"],"NOT_PERFORMED")


if __name__ == "__main__":
    unittest.main()
