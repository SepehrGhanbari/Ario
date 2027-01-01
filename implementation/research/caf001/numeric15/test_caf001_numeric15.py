import unittest, tempfile, pathlib, json
import caf001_numeric15 as a
M=a.load_manifest(pathlib.Path('numeric14_manifest.json'))
class Tests(unittest.TestCase):
    def test_frozen_cells(self):
        self.assertEqual(len(M['cells']),70)
        self.assertEqual(sum(c['limits']['input'] for c in M['cells']),143360)
        self.assertEqual(sum(c['limits']['output'] for c in M['cells']),3520)
    def test_wire_preservation(self):
        for c in M['cells']:
            with self.subTest(c=c['cell_id']):
                w=a.strict(a.wire(c))
                self.assertEqual(w['messages'][1]['content'],c['prompt'])
                self.assertEqual(w['messages'][0]['content'],a.SYSTEM)
                self.assertEqual(w['max_tokens'],c['limits']['output'])
                self.assertNotIn('response_format',w)
                self.assertEqual(w['temperature'],0)
                self.assertFalse(w['cache_prompt'])
    def test_routes(self):
        for route in ['/completion','/v1/chat/completions','/completions','/health?x=1','http://example.org/health','/tokenize/../completion']:
            with self.subTest(route=route),self.assertRaises(ValueError):a.request(route,b'{}')
        with self.assertRaises(ValueError):a.request('/health',b'{}')
        with self.assertRaises(ValueError):a.request('/tokenize')
    def test_manifest_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'x';p.write_bytes(pathlib.Path('numeric14_manifest.json').read_bytes()+b' ')
            with self.assertRaises(ValueError):a.load_manifest(p)
    def test_strict_json(self):
        for s in ['{"a":1,"a":2}','{"x":NaN}']:
            with self.assertRaises(ValueError):a.strict(s)
    def test_synthetic_measure(self):
        rs=[]
        for c in M['cells']:
            calls=[]
            def get(path,body=None):
                calls.append(path)
                if path=='/apply-template':
                    self.assertEqual(body,a.wire(c));return {'prompt':a.expected_render(c)}
                if path=='/tokenize':return {'tokens':[1,2,3]}
                if path=='/v1/chat/completions/input_tokens':return {'input_tokens':3}
                self.fail(path)
            r=a.measure(c,get);rs.append(r)
            self.assertEqual(r['tokens'],3)
            self.assertEqual(calls,['/apply-template','/tokenize','/v1/chat/completions/input_tokens'])
        self.assertEqual(len(a.paired(M,rs)),16)
    def test_bad_measure(self):
        c=M['cells'][10]
        for mode in ['render','count','bool','budget','negative']:
            def get(path,body=None):
                if path=='/apply-template':return {'prompt':'bad' if mode=='render' else a.expected_render(c)}
                if path=='/tokenize':return {'tokens':[1]*1025 if mode=='budget' else ([-1] if mode=='negative' else [1])}
                return {'input_tokens':1025 if mode=='budget' else (True if mode=='bool' else (2 if mode=='count' else 1))}
            with self.subTest(mode=mode),self.assertRaises(ValueError):a.measure(c,get)
    def test_bad_props(self):
        for mode in ['ok','health','ctx','slot','alias','template']:
            def get(path):
                if path=='/health':return {'status':'bad' if mode=='health' else 'ok'}
                return {'default_generation_settings':{'n_ctx':1 if mode=='ctx' else a.CTX},'total_slots':2 if mode=='slot' else 1,'model_alias':'bad' if mode=='alias' else 'mg02-qwen7b','chat_template':'bad' if mode=='template' else pathlib.Path('numeric15_pinned_template.txt').read_text().removesuffix('\n')}
            if mode=='ok': a.check_props(get)
            else:
                with self.subTest(mode=mode),self.assertRaises(ValueError):a.check_props(get)
    def test_missing_binary_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);x=p/'fake';x.write_bytes(b'fake')
            with self.assertRaises(ValueError):a.actual(M,p/'out',x,p)
            s=json.loads((p/'out/summary.json').read_bytes())
            self.assertEqual(s['actual_token_receipts'],0);self.assertEqual(s['status'],'NOT_READY')
if __name__=='__main__':unittest.main(verbosity=2)
