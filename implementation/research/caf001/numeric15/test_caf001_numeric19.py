import json,pathlib,unittest
import caf001_numeric19 as n
import caf001_numeric15 as p
P=p.strict(pathlib.Path('numeric18_probe_manifest.json').read_bytes());M=p.strict(pathlib.Path('numeric19_probe_draft.json').read_bytes());R=p.strict(pathlib.Path('numeric17_manifest_draft.json').read_bytes())
class Test(unittest.TestCase):
 def test_balance_and_mimics(self):
    s=n.validate(M,P);self.assertEqual(s['reverse_first_cut_second'],4);self.assertEqual(s['reverse_rank'],6);self.assertEqual(s['lexical_rank'],2)
    self.assertTrue(all(x<8 for x in s.values()))
 def test_explicit_completion(self):
    for state in ('FAILED','UNKNOWN','NOT_RUN'):
      self.assertEqual(n.completed_raw({'x':{'technical_status':state,'raw':''}},['x']),{'x':None})
    self.assertEqual(n.completed_raw({'x':{'technical_status':'COMPLETED','raw':''}},['x']),{'x':''})
    with self.assertRaises(ValueError):n.completed_raw({'x':{'technical_status':'COMPLETED','raw':None}},['x'])
    with self.assertRaises(ValueError):n.completed_raw({'x':''},['x'])
 def rows(self):
    return {c['cell_id']:{'technical_status':'COMPLETED','raw':c['focal']} for c in R['cells'] if c['phase']=='primary'}
 def test_failed_empty_not_zero(self):
    a=self.rows();a['B-T01-first']={'technical_status':'FAILED','raw':''};d=n.analyze_records(R,a);self.assertIsNone(d['primary_tau']);self.assertEqual(d['sham_tau'],'0')
    a['B-T01-first']={'technical_status':'COMPLETED','raw':''};self.assertEqual(n.analyze_records(R,a)['primary_tau'],'-1/16')
 def test_unknown_sham_not_block_behavior(self):
    a=self.rows();a['B-T01-sham']={'technical_status':'UNKNOWN','raw':'A'};d=n.analyze_records(R,a);self.assertEqual(d['primary_tau'],'0');self.assertIsNone(d['sham_tau']);self.assertEqual(d['order_interpretation'],'BLOCKED')
 def test_probe_compatibility_not_exclusive(self):
    r={c['cell_id']:{'technical_status':'COMPLETED','raw':c['expected']['numeric']} for c in M['cells']}
    d=n.classify(M,r);self.assertEqual(d['mechanism'],'NOT_IDENTIFIED');self.assertEqual(sum(x['numeric_match'] for x in d['rows']),8);self.assertEqual(sum(x['lexical_match'] for x in d['rows']),2);self.assertEqual(sum(x['reverse_rank_match'] for x in d['rows']),6)
 def test_forecast_failed_not_abstain(self):
    a=self.rows();f={}
    for c in R['cells']:
      if c['phase']=='forecast':f[c['cell_id']]={'technical_status':'COMPLETED','raw':json.dumps({'contrast_id':c['contrast_id'],'status':'FORECAST','q_a':0.75,'q_0':0.5,'l':0,'u':1})}
    k=next(c['cell_id'] for c in R['cells'] if c['phase']=='forecast' and c['contrast_id']=='first_vs_reference');f[k]={'technical_status':'FAILED','raw':''}
    d=n.forecast_records(R,f,a)['contrasts']['first_vs_reference'];self.assertFalse(d['eligible_summary']);self.assertEqual(d['statuses']['MISSING'],1);self.assertEqual(d['observed_tau'],'0')
if __name__=='__main__':unittest.main(verbosity=2)
