"""Illustrative public historical receipt adapter, NOT R22.30 runtime integration.
Legacy receipts stay byte-identical and imply genesis signer epoch. Future receipt
format is a NEW domain, signed together with signer_epoch. Governance op epoch is
not changed. Caller must provide verified committed transitions and receipt chain.
"""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes
from epoch_transition import canonical,parse,sha,p256,need,Rejected,uint,hexbytes,verify_p256

LEGACY='ARIO-R22.30-INTEGRATED-v1' # illustrative legacy fixture profile, not negotiated runtime pin
NEW='ARIO-R22.30-RECEIPT-SIGNER-EPOCH-TEST-v1'

def historical_pins(journal):
    floor,_,records=journal.read()
    key=journal.genesis['signer_spki'];epoch=journal.genesis['epoch'];start=1;ranges=[]
    for record in records:
        nxt=record['body']['next_floor'];boundary=nxt['generation']
        need(boundary>=start-1,'ROTATION_BOUNDARY')
        ranges.append((start,boundary,epoch,key));start=boundary+1
        epoch=nxt['epoch'];key=nxt['signer_spki']
    ranges.append((start,2**53-1,epoch,key))
    return ranges,floor

def verify_receipt(raw,ranges,*,expected_generation,expected_previous,expected_identity,legacy_profile=LEGACY):
    r=parse(raw);need(type(r) is dict,'RECEIPT')
    op=r.get('operation');need(type(op) is dict and set(op)=={'profile','identity','epoch','generation','previous','request_id','payload_sha256'},'OPERATION')
    need(op['profile']==legacy_profile and op['identity']==expected_identity and type(op['epoch']) is int and op['epoch']==1 and uint(op['generation']) and op['generation']==expected_generation and op['generation']>=1 and op['previous']==expected_previous,'OPERATION_BINDING')
    hexbytes(op['payload_sha256'],32)
    need(type(r.get('counter_after')) is int and r['counter_after']==op['generation']+1,'COUNTER')
    options=[(e,k) for lo,hi,e,k in ranges if lo<=op['generation']<=hi]
    need(len(options)==1,'EPOCH_RANGE');epoch,key=options[0];pub=p256(key)
    try:
        if set(r)=={'profile','operation','signature','counter_after'}:
            need(r['profile']==legacy_profile and epoch==ranges[0][2],'LEGACY_EPOCH')
            # Original R22.30 verifies DER ECDSA over operation bytes. Do not
            # retroactively require low-S on existing receipts.
            need(type(r['signature']) is str and 0<len(r['signature'])<=144 and len(r['signature'])%2==0,'DER_ENCODING')
            pub.verify(bytes.fromhex(r['signature']),canonical(op),ec.ECDSA(hashes.SHA256()))
        else:
            need(set(r)=={'profile','operation','signature','counter_after','signer_epoch'} and r['profile']==NEW and type(r['signer_epoch']) is int and r['signer_epoch']==epoch,'SIGNER_EPOCH')
            verify_p256(pub,r['signature'],canonical({k:v for k,v in r.items() if k!='signature'}))
    except (InvalidSignature,ValueError) as e:raise Rejected('RECEIPT_SIGNATURE_OR_FORMAT') from e
    return {'head':sha(raw),'signer_epoch':epoch,'authority':'NONE'}
