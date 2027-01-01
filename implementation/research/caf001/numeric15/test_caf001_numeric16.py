import copy,unittest,pathlib,json
import caf001_numeric16 as n
import caf001_numeric15 as p
O=p.load_manifest(pathlib.Path('numeric14_manifest.json'))
M=p.strict(pathlib.Path('numeric16_manifest.json').read_bytes())
class Test(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(len(n.verify(O,M)),16)
        self.assertEqual(p.file_sha(pathlib.Path('numeric16_manifest.json')),'8421d451ae0c86dd6131d7c9c5243dcd9b86ae7b0427eec30048ecfa63883fab')
    def test_all_semantics(self):
        for t in M['templates']:
            self.assertTrue(n.validate_template(t)['matching'])
    def test_tamper(self):
        for arm in n.ARMS:
            c=copy.deepcopy(M);c['templates'][0]['cards'][arm]['prompt']+=' '
            with self.assertRaises(ValueError):n.verify(O,c)
    def test_forecast_no_outcomes(self):
        for c in M['cells'][:10]:
            b=json.loads(c['prompt']);self.assertEqual(len(b['templates']),16)
            self.assertFalse(set(b)&{'outcomes','responses','results','tau'})
    def test_routes(self):
        with self.assertRaises(ValueError):p.request('/v1/chat/completions',b'{}')
    def fake(self):
        # Deliberate byte-index synthetic fixture, NOT actual tokens.
        out=[]
        for c in M['cells']:
            r=list(p.expected_render(c).encode()) if c['phase']!='forecast' else [1]
            out.append({'cell_id':c['cell_id'],'phase':c['phase'],'wire_sha256':p.sha(p.wire(c)),'render_sha256':p.sha(p.expected_render(c).encode()),'ids':r,'tokens':len(r),'token_ids_sha256':p.sha(p.raw(r))})
        return out
    def test_synthetic_gate(self):
        d=n.audit_tokens(M,self.fake());self.assertEqual(d['matched_templates'],16);self.assertEqual(d['repeat_receipt_matches'],12)
    def test_mismatch(self):
        r=self.fake();x=next(z for z in r if z['cell_id']=='B-T01-sham');x['ids'][0]+=1;x['token_ids_sha256']=p.sha(p.raw(x['ids']))
        d=n.audit_tokens(M,r);self.assertEqual(d['matched_templates'],15);self.assertEqual(d['status'],'TOKEN_GATE_FAIL')
    def test_missing(self):
        with self.assertRaises(ValueError):n.audit_tokens(M,self.fake()[:-1])
    def test_corrupt(self):
        r=self.fake();r[0]['ids'][0]+=1
        with self.assertRaises(ValueError):n.audit_tokens(M,r)
if __name__=='__main__':unittest.main(verbosity=2)
