"""Public, offline verification of a TEST_ONLY Sigsum commitment receipt.
No raw attestation, key material, external requests or approval of signer.
"""
import base64, hashlib, json, sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
H=lambda b:hashlib.sha256(b).digest()
LOG=bytes.fromhex('4644af2abd40f4895a003bca350f9d5912ab301a49c77f13e5b6d905c20a5fe6')
WITNESSES={name:bytes.fromhex(key) for name,key in [
 ('poc.sigsum.org/nisse','1c25f8a44c635457e2e391d1efbca7d4c2951a0aef06225a881e46b98962ac6c'),
 ('rgdd.se/poc-witness','28c92a5a3a054d317c86fc2eeb6a7ab2054d6217100d0be67ded5b74323c5806'),
 ('witness1.smartit.nu/witness1','f4855a0f46e8a3e23bb40faf260ee57ab8a18249fa402f2ca2d28a60e1a3130e')]}
POLICY='2dfadcc13f67f8be96e1453e1278621107709deda3e4410225fa7a38cc4585eb'
def check(ok,why):
    if not ok: raise ValueError(why)
def parse(s):
    out={}
    for line in s.splitlines():
        if line:
            k,v=line.split('=',1);out.setdefault(k,[]).append(v)
    return out
def one(d,k):
    check(len(d.get(k,[]))==1,'FIELD_'+k);return d[k][0]
def bhex(s,n):
    b=bytes.fromhex(s);check(len(b)==n and b.hex()==s,'HEX');return b
def sig(k,s,m):Ed25519PublicKey.from_public_bytes(k).verify(s,m)
def pos(s):
    check(s.isascii() and s.isdigit() and 0<len(s)<=19,'POSITION')
    n=int(s);check(str(n)==s and n<2**63,'POSITION');return n
def verify(d,expected_message):
    check(d['scope']=='TEST_ONLY' and d['authority']=='NONE' and d['policy_sha256']==POLICY,'SCOPE_POLICY')
    check(d['hardware_attestation']=='NOT_ESTABLISHED' and d['signer_authorization']=='NONE','LIMITS')
    req=parse(d['request']);check(set(req)=={'message','signature','public_key'},'REQUEST_SCHEMA')
    msg=bhex(one(req,'message'),32);check(msg.hex()==expected_message,'COMMITMENT_PIN')
    sender=bhex(one(req,'public_key'),32);ss=bhex(one(req,'signature'),64)
    sig(sender,ss,b'sigsum.org/v1/tree-leaf\0'+H(msg))
    head=parse(d['head']);check(set(head)=={'size','root_hash','signature','cosignature'},'HEAD_SCHEMA')
    size=pos(one(head,'size'));root=bhex(one(head,'root_hash'),32)
    sth=b'sigsum.org/v1/tree/'+H(LOG).hex().encode()+b'\n'+str(size).encode()+b'\n'+base64.b64encode(root)+b'\n'
    sig(LOG,bhex(one(head,'signature'),64),sth)
    known={H(v).hex():(k,v) for k,v in WITNESSES.items()};valid=set();seen=set()
    for c in head['cosignature']:
        kid,ts,raw=c.split();bhex(kid,32);pos(ts);signature=bhex(raw,64)
        check(kid not in seen,'DUPLICATE');seen.add(kid)
        if kid in known:
            name,key=known[kid];sig(key,signature,b'cosignature/v1\ntime '+ts.encode()+b'\n'+sth);valid.add(name)
    check(len(valid)>=2,'QUORUM')
    inc=parse(d['inclusion']);check(set(inc)<= {'leaf_index','node_hash'},'INCLUSION_SCHEMA')
    index=pos(one(inc,'leaf_index'));check(index<size,'INDEX')
    leaf=H(b'\x00'+H(msg)+ss+H(sender))
    # Recursively reconstruct using the largest power-of-two split below n.
    nodes=iter(bhex(n,32) for n in inc.get('node_hash',[]))
    def rec(i,n):
        if n==1:return leaf
        k=1<<((n-1).bit_length()-1)
        if i<k:return H(b'\x01'+rec(i,k)+next(nodes))
        return H(b'\x01'+next_right(rec(i-k,n-k)))
    def next_right(right):return next(nodes)+right
    got=rec(index,size)
    check(next(nodes,None) is None and got==root,'MERKLE')
    check(d['size']==size and d['leaf_index']==index and set(d['witness_names'])==valid and d['witness_count']==len(valid) and d['quorum']==2,'SUMMARY')
    return {'status':'OFFLINE_VERIFIED_TEST_ONLY','witnesses':sorted(valid),'quorum':2,'tree_size':size,'leaf_index':index,'leaf_hash':leaf.hex(),'hardware_attestation':'NOT_ESTABLISHED','authority':'NONE'}
if __name__=='__main__':
    p=Path(sys.argv[1]);raw=p.read_bytes()
    check(len(raw)<65536,'RECEIPT_SIZE')
    result=verify(json.loads(raw),sys.argv[2])
    print(json.dumps(result,sort_keys=True))
