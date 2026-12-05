"""Synthetic response fixtures; real Windows child-process exits, no TPM operations."""
import hashlib,os,sqlite3,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
from contextlib import closing
sys.path.insert(0,str(Path(__file__).parent))
import atomic_aik_creation_evidence as a
def b2(b):return struct.pack('>H',len(b))+b
def fixture(data=b'synthetic creation data',bad=False):
    params=b2(b'synthetic wrapped blob')+b2(b'synthetic public')+b2(data)+b2(b'0'*32 if bad else hashlib.sha256(data).digest())+struct.pack('>HI',0x8021,0x40000001)+b2(b'test ticket')
    return struct.pack('>I',len(params))+params+b'\0\0\x01\0\0'
def validator(b):
    if b!=b'synthetic public':raise ValueError('PUBLIC')
    return b'synthetic DER'
INTENT={'scope':'TEST_ONLY','authority':'NONE'}
if len(sys.argv)>1 and sys.argv[1]=='worker':
    phase=sys.argv[3]
    a.record(Path(sys.argv[2]),fixture(),validator,lambda p:os._exit(42) if p==phase else None)
    sys.exit(99)
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'capture.db';a.initialize(self.path,INTENT)
    def tearDown(self):self.tmp.cleanup()
    def assert_blocked(self):
        with self.assertRaises((ValueError,sqlite3.Error)):a.readback(self.path,validator)
    def test_intent_is_not_authority(self):self.assert_blocked()
    def test_capture(self):
        self.assertEqual(a.record(self.path,fixture(),validator),'CAPTURED')
        self.assertEqual(a.readback(self.path,validator)['key_use'],'NOT_AUTHORIZED')
        with closing(sqlite3.connect(self.path,isolation_level=None)) as db:self.assertEqual(db.execute('SELECT raw FROM capture').fetchone()[0],fixture())
    def test_bad_hash_quarantined(self):
        raw=fixture(bad=True);self.assertEqual(a.record(self.path,raw,validator),'QUARANTINED');self.assert_blocked()
        with closing(sqlite3.connect(self.path,isolation_level=None)) as db:self.assertEqual(db.execute('SELECT raw FROM capture').fetchone()[0],raw)
    def test_truncated_quarantined(self):
        self.assertEqual(a.record(self.path,fixture()[:-2],validator),'QUARANTINED');self.assert_blocked()
    def test_no_overwrite(self):
        a.record(self.path,fixture(),validator)
        with self.assertRaises(ValueError):a.record(self.path,fixture(b'new'),validator)
        self.assertEqual(a.readback(self.path,validator)['response_sha256'],a.sha(fixture()))
    def test_tamper(self):
        a.record(self.path,fixture(),validator)
        with closing(sqlite3.connect(self.path,isolation_level=None)) as db:db.execute('UPDATE capture SET raw=?',(fixture(b'new'),))
        self.assert_blocked()
    def test_manifest_tamper(self):
        a.record(self.path,fixture(),validator)
        with closing(sqlite3.connect(self.path,isolation_level=None)) as db:db.execute('UPDATE capture SET manifest=?',(b'{}',))
        self.assert_blocked()
    def crash(self,phase,committed):
        r=subprocess.run([sys.executable,'-IB',__file__,'worker',str(self.path),phase],check=False)
        self.assertEqual(r.returncode,42)
        db=a.connect(self.path);db.close()
        if committed:self.assertEqual(a.readback(self.path,validator)['response_sha256'],a.sha(fixture()))
        else:
            self.assert_blocked()
            with closing(sqlite3.connect(self.path,isolation_level=None)) as db:self.assertEqual(db.execute('SELECT state,raw FROM capture').fetchone(),('INTENT',None))
    def test_exit_before_update(self):self.crash('before_update',False)
    def test_exit_before_commit(self):self.crash('before_commit',False)
    def test_exit_after_commit(self):self.crash('after_commit',True)
class CreationContextTests(unittest.TestCase):
    def test_context_binding(self):
        parent=b'\x00\x0b'+b'p'*32
        nonce=b'n'*32
        data=struct.pack('>I',0)+b2(b'')+b'\x01'+struct.pack('>H',0x0b)+b2(parent)+b2(parent)+b2(nonce)
        intent=dict(INTENT,profile='ECDSA_P256_SHA256_RESTRICTED_AIK_ATOMIC_V1',parent_public_sha256=(b'p'*32).hex(),creation_nonce=nonce.hex())
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'capture.db';a.initialize(path,intent)
            self.assertEqual(a.record(path,fixture(data),validator),'CAPTURED')
            self.assertEqual(a.readback(path,validator)['key_use'],'NOT_AUTHORIZED')
    def test_context_nonce_mismatch(self):
        parent=b'\x00\x0b'+b'p'*32
        data=struct.pack('>I',0)+b2(b'')+b'\x01'+struct.pack('>H',0x0b)+b2(parent)+b2(parent)+b2(b'n'*32)
        intent=dict(INTENT,profile='ECDSA_P256_SHA256_RESTRICTED_AIK_ATOMIC_V1',parent_public_sha256=(b'p'*32).hex(),creation_nonce=(b'x'*32).hex())
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'capture.db';a.initialize(path,intent)
            self.assertEqual(a.record(path,fixture(data),validator),'QUARANTINED')
            with self.assertRaises(ValueError):a.readback(path,validator)
    def test_context_parent_mismatch(self):
        parent=b'\x00\x0b'+b'p'*32
        nonce=b'n'*32
        data=struct.pack('>I',0)+b2(b'')+b'\x01'+struct.pack('>H',0x0b)+b2(parent)+b2(parent)+b2(nonce)
        intent=dict(INTENT,profile='ECDSA_P256_SHA256_RESTRICTED_AIK_ATOMIC_V1',parent_public_sha256=(b'x'*32).hex(),creation_nonce=nonce.hex())
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'capture.db';a.initialize(path,intent)
            self.assertEqual(a.record(path,fixture(data),validator),'QUARANTINED')
            with self.assertRaises(ValueError):a.readback(path,validator)
if __name__=='__main__':unittest.main(verbosity=2)
