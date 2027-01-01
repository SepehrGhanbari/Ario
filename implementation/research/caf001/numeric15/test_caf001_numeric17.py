import unittest,pathlib,json,copy
import caf001_numeric17 as n
import caf001_numeric15 as p
M=json.loads(pathlib.Path('numeric17_manifest_draft.json').read_text())
OLD=json.loads(pathlib.Path('numeric16_manifest.json').read_text())
class Test(unittest.TestCase):
 def test_deterministic_manifest(self):
    self.assertEqual(M,n.build(OLD))
    self.assertEqual([c['cell_id'] for c in M['cells']],[c['cell_id'] for c in OLD['cells']])
    self.assertEqual(p.file_sha(pathlib.Path('numeric16_manifest.json')),n.PARENT)
 def test_all_byte_matches(self):
    for t in M['templates']:
        self.assertEqual(len(t['sham_match']['changed_byte_indices']),6)
        self.assertTrue(t['sham_match']['matching'])
 def test_raw_parser(self):
    data=[('A',1,True),('a',1,False),('A\n',1,True),(' b ',0,False),('answer: A',0,False),('A B',0,False),('TAG=ABC',0,False),('',0,False),(None,None,None),('Ａ',0,False)]
    for raw,y,f in data:
        with self.subTest(raw=raw):d=n.parse_choice(raw,'A');self.assertEqual((d['Y'],d['uppercase_format']),(y,f))
 def complete(self):
    return {c['cell_id']:c['focal'] for c in M['cells'] if c['phase']=='primary'}
 def test_pc_a_zero(self):
    r=self.complete()
    for c in M['cells']:
        if c['phase']=='primary' and c['arm']=='sham':r[c['cell_id']]=c['focal'].lower()
    d=n.analyze(M,r);self.assertEqual(d['primary_tau'],'0');self.assertEqual(d['sham_tau'],'0');self.assertEqual(d['bad_templates'],[])
 def test_pc_a_known_positive_negative(self):
    for arm,want in [('reference','1/4'),('first','-1/4')]:
        r=self.complete()
        for t in M['templates'][:4]:r['B-'+t['id']+'-'+arm]='B' if t['focal']=='A' else 'A'
        self.assertEqual(n.analyze(M,r)['primary_tau'],want)
 def test_missing_vs_invalid(self):
    r=self.complete();r['B-T01-first']='';d=n.analyze(M,r);self.assertEqual(d['primary_tau'],'-1/16');self.assertEqual(d['order_interpretation'],'BLOCKED')
    del r['B-T01-first'];self.assertIsNone(n.analyze(M,r)['primary_tau'])
    r=self.complete();del r['B-T01-sham'];d=n.analyze(M,r);self.assertEqual(d['primary_tau'],'0');self.assertIsNone(d['sham_tau']);self.assertEqual(d['order_interpretation'],'BLOCKED')
 def test_cancellation(self):
    r=self.complete()
    for t in M['templates'][:2]:
        z='B' if t['focal']=='A' else 'A'
        r['B-'+t['id']+('-reference' if t['id']=='T01' else '-sham')]=z
    d=n.analyze(M,r);self.assertEqual(d['sham_tau'],'0');self.assertEqual(len(d['bad_templates']),2);self.assertEqual(d['order_interpretation'],'BLOCKED')
 def test_unknown_cell(self):
    r=self.complete();r['bogus']='A'
    with self.assertRaises(ValueError):n.analyze(M,r)
 def test_pc_b_preexisting_packet(self):
    kpath=pathlib.Path('numeric16_pc_b_key.json')
    if not kpath.exists():self.skipTest('private held-out key required; no coding validation inferred')
    packet=json.loads(pathlib.Path('numeric16_pc_b_blind_packet.json').read_text());key=json.loads(kpath.read_text())
    for r,k in zip(packet['rows'],key['rows']):
        d=n.parse_forecast(r['raw'],'c')
        with self.subTest(id=r['id']):self.assertEqual(d['status'],k['status']);self.assertEqual(d.get('interval'),k['interval']);self.assertEqual(d.get('d'),k['difference']);self.assertEqual(d.get('extra_discrepancy',False),k['extra_discrepancy'])
 def test_forecast_exact_decimals(self):
    d=n.parse_forecast('{"contrast_id":"c","status":"FORECAST","q_a":0.1,"q_0":0.7,"l":-0.6,"u":-0.6}','c')
    self.assertEqual(d['d'],'-3/5');self.assertEqual(d['interval'],'COVERING')
 def test_probe_separation(self):
    d=n.probe();self.assertEqual(len(d['probes']),4)
    for r in d['probes']:self.assertNotEqual(r['numeric'],r['lexical'])
 def test_forecast_visible_only(self):
    for c in M['cells'][:10]:
        d=json.loads(c['prompt']);self.assertEqual(d['Y'],n.Y);self.assertFalse(set(d)&{'outcomes','results','responses','tau'})
if __name__=='__main__':unittest.main(verbosity=2)
