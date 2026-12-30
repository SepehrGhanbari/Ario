"""Read-only live Sepolia P256VERIFY checks using a captured Windows CNG sample.

No wallet, private key, test ETH, deployment or transaction is used. Each check
is a JSON-RPC eth_call to the EIP-7951 precompile at 0x100. Two public RPC
providers must agree on valid low-S, valid high-S twin and invalid-digest cases.
Public RPC agreement is useful interoperability evidence, not independent
consensus proof or production custody.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CHAIN_ID = "0xaa36a7"  # 11155111
PRECOMPILE = "0x0000000000000000000000000000000000000100"
SUCCESS = "0x" + ("0" * 63) + "1"
GAS = "0x100000"

RPCS = (
    ("PublicNode", "https://ethereum-sepolia-rpc.publicnode.com"),
    ("Tenderly", "https://sepolia.gateway.tenderly.co"),
)


def rpc_call(url: str, method: str, params: list, request_id: int) -> object:
    payload = json.dumps(
        {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params},
        separators=(",", ":"),
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Ario-R63-read-only-EIP7951-probe/1.0",
        },
        method="POST",
    )

    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                body = response.read(1_000_001)
            if len(body) > 1_000_000:
                raise RuntimeError("RPC response exceeded 1 MB")
            decoded = json.loads(body.decode("utf-8"))
            if not isinstance(decoded, dict) or decoded.get("id") != request_id:
                raise RuntimeError("Malformed JSON-RPC response or mismatched id")
            if "error" in decoded:
                raise RuntimeError("JSON-RPC error: " + json.dumps(decoded["error"])[:500])
            if "result" not in decoded:
                raise RuntimeError("JSON-RPC response has no result")
            return decoded["result"]
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(1 + attempt * 2)
    raise RuntimeError(f"{method} failed at {url}: {last_error}")


def load_capture(path: str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    expected = {
        "schema",
        "message_utf8",
        "digest_sha256",
        "signature_low_s_p1363",
        "signature_high_s_p1363",
        "public_qx",
        "public_qy",
        "p256verify_input",
    }
    if not isinstance(data, dict) or set(data) != expected:
        raise ValueError("CNG capture schema mismatch")
    if data["schema"] != "ARIO_R63_CNG_CAPTURE_V1":
        raise ValueError("Unsupported CNG capture schema")
    return data


def call_precompile(url: str, frame: bytes, block_tag: str, request_id: int) -> str:
    if len(frame) != 160:
        raise ValueError("P256VERIFY frame must be exactly 160 bytes")
    return rpc_call(
        url,
        "eth_call",
        [{"to": PRECOMPILE, "data": "0x" + frame.hex(), "gas": GAS}, block_tag],
        request_id,
    )


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python verify_sepolia_precompile.py <cng-capture.json>")

    sample = load_capture(sys.argv[1])
    digest = bytes.fromhex(sample["digest_sha256"])
    low_signature = bytes.fromhex(sample["signature_low_s_p1363"])
    high_signature = bytes.fromhex(sample["signature_high_s_p1363"])
    qx = bytes.fromhex(sample["public_qx"])
    qy = bytes.fromhex(sample["public_qy"])
    low_frame = bytes.fromhex(sample["p256verify_input"])

    if len(digest) != 32 or len(low_signature) != 64 or len(high_signature) != 64:
        raise ValueError("Invalid digest or P1363 signature length")
    if len(qx) != 32 or len(qy) != 32 or len(low_frame) != 160:
        raise ValueError("Invalid public coordinate or P256VERIFY frame length")
    if low_frame != digest + low_signature[:32] + low_signature[32:] + qx + qy:
        raise ValueError("Captured P256VERIFY frame does not match its fields")

    # EIP-7951 accepts ECDSA's mathematically equivalent high-S form; Ario's
    # application contract independently applies low-S as a stricter policy.
    high_frame = digest + high_signature[:32] + high_signature[32:] + qx + qy
    changed_digest = bytes([digest[0] ^ 1]) + digest[1:]
    invalid_frame = changed_digest + low_signature[:32] + low_signature[32:] + qx + qy

    # Pin both providers to the same block height and hash. The latest heads
    # may differ by a block while requests are being made; selecting the lower
    # head gives both RPCs a common recent state instead of mixing "latest".
    provider_heads = {}
    for index, (name, url) in enumerate(RPCS, start=1):
        chain_id = rpc_call(url, "eth_chainId", [], 100 * index + 1)
        if str(chain_id).lower() != CHAIN_ID:
            raise RuntimeError(f"{name}: unexpected chain id {chain_id!r}")
        head_hex = rpc_call(url, "eth_blockNumber", [], 100 * index + 2)
        provider_heads[name] = {"url": url, "chain_id": chain_id, "head": int(head_hex, 16)}

    common_height = min(item["head"] for item in provider_heads.values())
    common_tag = hex(common_height)
    block_records = {}
    for index, (name, item) in enumerate(provider_heads.items(), start=1):
        block = rpc_call(
            item["url"],
            "eth_getBlockByNumber",
            [common_tag, False],
            200 * index + 1,
        )
        if not isinstance(block, dict) or str(block.get("number", "")).lower() != common_tag:
            raise RuntimeError(f"{name}: could not retrieve exact common block {common_tag}")
        block_hash = str(block.get("hash", "")).lower()
        if len(block_hash) != 66 or not block_hash.startswith("0x"):
            raise RuntimeError(f"{name}: malformed block hash at common block {common_tag}")
        block_records[name] = block_hash

    if len(set(block_records.values())) != 1:
        raise RuntimeError(
            "RPC providers disagree on block hash at common height "
            + common_tag
            + ": "
            + json.dumps(block_records, sort_keys=True)
        )
    common_hash = next(iter(block_records.values()))

    results = {}
    for index, (name, item) in enumerate(provider_heads.items(), start=1):
        url = item["url"]
        base_id = 300 * index
        low_result = call_precompile(url, low_frame, common_tag, base_id + 1)
        high_result = call_precompile(url, high_frame, common_tag, base_id + 2)
        invalid_result = call_precompile(url, invalid_frame, common_tag, base_id + 3)

        if str(low_result).lower() != SUCCESS:
            raise RuntimeError(f"{name}: live EIP-7951 rejected the captured CNG low-S signature: {low_result!r}")
        if str(high_result).lower() != SUCCESS:
            raise RuntimeError(f"{name}: EIP-7951 did not accept the mathematically equivalent high-S twin: {high_result!r}")
        if str(invalid_result).lower() != "0x":
            raise RuntimeError(f"{name}: changed-digest negative control did not return empty output: {invalid_result!r}")

        results[name] = {
            "chain_id": item["chain_id"],
            "provider_head": item["head"],
            "common_block": common_height,
            "common_block_hash": common_hash,
            "valid_low_s": "PASS",
            "valid_high_s_twin": "PASS",
            "changed_digest_negative": "PASS",
        }
        print(
            f"{name}: chain_id={item['chain_id']} head={item['head']} "
            f"common_block={common_height} hash={common_hash} "
            "low_s=PASS high_s_twin=PASS changed_digest=EMPTY_PASS"
        )

    print(
        "RESULT=PASS "
        "LIVE_SEPOLIA_EIP7951=EXECUTED_WITH_READ_ONLY_ETH_CALL_AT_PINNED_COMMON_BLOCK "
        "TRANSACTIONS=0 DEPLOYMENTS=0 WALLETS=0 PRIVATE_KEYS=0 TEST_ETH=0"
    )
    print("COMMON_BLOCK=" + common_tag + " COMMON_BLOCK_HASH=" + common_hash)
    print("RPC_AGREEMENT=" + json.dumps(results, sort_keys=True))
    print("CUSTODY_OR_PRODUCTION_AUTHORITY=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
