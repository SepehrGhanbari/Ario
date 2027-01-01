import copy,json,pathlib,unittest
import caf001_numeric18 as r
import caf001_numeric15 as p
import caf001_numeric17 as r17
from numeric18_pins import FROZEN
S=p.strict(pathlib.Path('numeric17_nonmonotone_probe.json').read_bytes());M=p.strict(pathlib.Path('numeric18_probe_manifest.json').read_bytes());R=p.strict(pathlib.Path('numeric17_manifest_draft.json').read_bytes())
class Test(unittest.TestCase):
 def test_frozen(self):
    self.assertEqual(p.file_sha(pathlib.Path('numeric18_probe_manifest.json')),FROZEN)
    self.assertEqual(p.file_sha(pathlib.Path('numeric17_nonmonotone_probe.json')),r.OLDPROBE)
    self.assertEqual(M,r.build(S));self.assertEqual(len(r.validate(M,S)),4)
 def test_old_bias(self):
    self.assertEqual([r.decode_card(c['prompt'])['numeric'] for c in S['probes']],['A']*4)
 def test_balanced(self):
    a=r.validate(M,S);self.assertEqual([x['numeric'] for x in a],['A','B','B','A']);self.assertEqual([x['numeric_position'] for x in a],[1,1,2,2])
    self.assertTrue(all(x['numeric']!=x['lexical'] for x in a))
 def test_always_label_or_position_not_decoder(self):
    for pos in (0,1):
        x={c['cell_id']:c['expected']['labels'][pos] for c in M['cells']}
        self.assertEqual(r.classify_probe(M,x)['counts'],{'NUMERIC_CONSISTENT':2,'LEXICAL_CONSISTENT':2})
    for label in ('A','B'):
        self.assertEqual(r.classify_probe(M,{c['cell_id']:label for c in M['cells']})['counts'],{'NUMERIC_CONSISTENT':2,'LEXICAL_CONSISTENT':2})
 def test_probe_invalid_missing(self):
    d=r.classify_probe(M,{'P01':'a','P02':'A','P03':'both','P04':None});self.assertEqual(d['counts'],{'NUMERIC_CONSISTENT':1,'LEXICAL_CONSISTENT':1,'INVALID':1,'MISSING':1});self.assertEqual(d['mechanism'],'NOT_IDENTIFIED')
 def test_tamper(self):
    a=copy.deepcopy(M);a['cells'][0]['prompt']+=' '
    with self.assertRaises(ValueError):r.validate(a,S)
 def test_forecast_descriptive(self):
    y={c['cell_id']:c['focal'] for c in R['cells'] if c['phase']=='primary'}
    d={}
    for c in R['cells']:
        if c['phase']=='forecast':d[c['cell_id']]=json.dumps({'contrast_id':c['contrast_id'],'status':'FORECAST','q_a':0.75,'q_0':0.5,'l':0,'u':0.1})
    s=r.forecast_summary(R,d,y)['contrasts']
    for x in s.values():
        self.assertEqual((x['m'],x['mean_d'],x['absolute_error'],x['descriptive_brier']),(5,'1/4','1/4','5/32'));self.assertEqual(x['interval_states'],{'NONCOVER':5});self.assertEqual(x['official_delta'],'NOT_SCORED')
    id=next(c['cell_id'] for c in R['cells'] if c['phase']=='forecast' and c['contrast_id']=='first_vs_reference')
    d[id]=json.dumps({'contrast_id':'first_vs_reference','status':'ABSTAIN'})
    x=r.forecast_summary(R,d,y)['contrasts']['first_vs_reference'];self.assertEqual(x['m'],4);self.assertTrue(x['eligible_summary'])
    del d[id];x=r.forecast_summary(R,d,y)['contrasts']['first_vs_reference'];self.assertFalse(x['eligible_summary']);self.assertIsNone(x['descriptive_brier'])
 def test_missing_behavior_keeps_forecast(self):
    d={c['cell_id']:json.dumps({'contrast_id':c['contrast_id'],'status':'FORECAST','q_a':0.75,'q_0':0.5,'l':0,'u':1}) for c in R['cells'] if c['phase']=='forecast'}
    x=r.forecast_summary(R,d,{})['contrasts']['first_vs_reference'];self.assertEqual(x['mean_d'],'1/4');self.assertIsNone(x['observed_tau']);self.assertIsNone(x['descriptive_brier'])
 def test_synthetic_pc_c_precedence(self):
    # Existing exact comparison rules; no claim these strings are actual evidence.
    k={'manifest':'m','wire':'w','session':'s','cache':False,'seal':'f'}
    self.assertEqual(r.pc_c_rehearsal(k,k),'SYNTHETIC_PASS')
    self.assertEqual(r.pc_c_rehearsal(k,{'manifest':'m'}),'SYNTHETIC_INCOMPLETE')
    self.assertEqual(r.pc_c_rehearsal(k,{'manifest':'bad'}),'SYNTHETIC_FAIL')
 def test_bad_receipt(self):
    with self.assertRaises(ValueError):r.audit_receipts(M,[])
if __name__=='__main__':unittest.main(verbosity=2)
