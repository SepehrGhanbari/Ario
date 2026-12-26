// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {ArioR63P256ConsumeRegistry} from "../src/ArioR63P256ConsumeRegistry.sol";

interface Vm {
    function etch(address target, bytes calldata code) external;
    function store(address target, bytes32 slot, bytes32 value) external;
    function warp(uint256 timestamp) external;
    function chainId(uint256 newChainId) external;
    function expectRevert(bytes4 selector) external;
    function expectCall(address callee, bytes calldata data) external;
}

contract P256PrecompileMock {
    fallback() external {
        assembly ("memory-safe") {
            if iszero(eq(calldatasize(), 160)) { return(0, 0) }
            switch sload(0)
            case 1 {
                mstore(0, 1)
                return(0, 32)
            }
            case 2 {
                mstore(0, 2)
                return(0, 32)
            }
            case 3 {
                mstore(31, 1)
                return(31, 1)
            }
            default { return(0, 0) }
        }
    }
}

contract ArioR63P256ConsumeRegistryTest {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    address private constant PRECOMPILE = address(0x100);
    uint256 private constant FOUNDER_X = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296;
    uint256 private constant FOUNDER_Y = 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5;
    uint256 private constant ARIO_X = 0x7cf27b188d034f7e8a52380304b51ac3c08969e277f21b35a60b48fc47669978;
    uint256 private constant ARIO_Y = 0x07775510db8ed040293d9ac69f7430dbba7dade63ce982299e04b79d227873d1;
    uint256 private constant SIGNER_X = 0x5ecbe4d1a6330a44c8f7ef951d4bf165e6c6b721efada985fb41661bc6e7fd6c;
    uint256 private constant SIGNER_Y = 0x8734640c4998ff7e374b06ce1a64a2ecd82ab036384fb83d9a79b127a27d5032;
    uint256 private constant CURVE_N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551;
    bytes32 private constant SCOPE = keccak256("ARIO_R63_SYNTHETIC_SCOPE");
    bytes32 private constant DEPLOYMENT = keccak256("ARIO_R63_SYNTHETIC_DEPLOYMENT");
    ArioR63P256ConsumeRegistry private registry;

    function setUp() public {
        vm.etch(PRECOMPILE, type(P256PrecompileMock).runtimeCode);
        vm.store(PRECOMPILE, bytes32(0), bytes32(uint256(1)));
        registry = _deploy();
    }

    function test_dualApprovalReceiptAndExactReplay() public {
        ArioR63P256ConsumeRegistry.Request memory r = _request(keccak256("intent-one"));
        bytes32 digest = registry.requestDigest(r);
        vm.expectCall(PRECOMPILE, abi.encodePacked(digest, uint256(1), uint256(1), FOUNDER_X, FOUNDER_Y));
        vm.expectCall(PRECOMPILE, abi.encodePacked(digest, uint256(1), uint256(1), ARIO_X, ARIO_Y));
        bytes32 id = registry.submit(r, _sig(), _sig());
        _assert(registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.PENDING, "not pending");
        _assert(registry.activeActionId() == id && registry.latestSeq() == 1, "consume not recorded");
        bytes32 receiptDigest = registry.receiptDigestFor(id);
        vm.expectCall(PRECOMPILE, abi.encodePacked(receiptDigest, uint256(1), uint256(1), SIGNER_X, SIGNER_Y));
        _assert(registry.complete(id, _sig()), "completion failed");
        uint64 seq = registry.latestSeq();
        _assert(registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.COMPLETE, "not complete");
        _assert(registry.getRecord(id).receiptR == 1 && registry.getRecord(id).receiptS == 1, "receipt absent");
        _assert(registry.activeActionId() == bytes32(0), "active not cleared");
        _assert(registry.complete(id, _sig()) && registry.latestSeq() == seq, "replay not idempotent");
    }

    function test_founderAloneCannotApprove() public {
        ArioR63P256ConsumeRegistry.Request memory r = _request(keccak256("founder-alone"));
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidArioSignature.selector);
        registry.submit(r, _sig(), bytes(""));
        _assert(registry.latestSeq() == 0, "state changed");
    }

    function test_arioVetoAloneNeverOpensSignerPath() public {
        ArioR63P256ConsumeRegistry.Request memory r = _request(keccak256("ario-veto"));
        r.decision = ArioR63P256ConsumeRegistry.Decision.ARIO_VETO;
        bytes32 id = registry.submit(r, bytes(""), _sig());
        _assert(registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.VETOED, "veto absent");
        _assert(registry.activeActionId() == bytes32(0), "veto opened signer path");
        vm.expectRevert(ArioR63P256ConsumeRegistry.ActionNotPending.selector);
        registry.complete(id, _sig());
    }

    function test_founderOrArioCanVetoPending() public {
        bytes32 id = registry.submit(_request(keccak256("pending-veto")), _sig(), _sig());
        registry.vetoPending(id, ArioR63P256ConsumeRegistry.Actor.ARIO, _sig());
        _assert(registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.VETOED, "pending veto absent");
        _assert(registry.latestSeq() == 2, "veto head not advanced");
        vm.expectRevert(ArioR63P256ConsumeRegistry.ActionNotPending.selector);
        registry.complete(id, _sig());
    }

    function test_differentIntentIdCanRepresentSameSemanticPayload_EXPECTED_RED() public {
        bytes32 payload = keccak256("same-semantic-action-payload");
        bytes32 policy = keccak256("same-semantic-action-policy");
        bytes32 epoch = keccak256("same-semantic-epoch");

        ArioR63P256ConsumeRegistry.Request memory first = _request(keccak256("caller-slot-a"));
        first.payloadDigest = payload;
        first.policyDigest = policy;
        first.epochId = epoch;
        bytes32 firstId = registry.submit(first, _sig(), _sig());
        registry.complete(firstId, _sig());

        ArioR63P256ConsumeRegistry.Request memory second = _request(keccak256("caller-slot-b"));
        second.payloadDigest = payload;
        second.policyDigest = policy;
        second.epochId = epoch;
        _assert(first.intentId != second.intentId, "fixture intent IDs must differ");
        _assert(first.payloadDigest == second.payloadDigest, "semantic payload changed");
        _assert(first.policyDigest == second.policyDigest, "semantic policy changed");
        _assert(first.epochId == second.epochId, "semantic epoch changed");

        // EXPECTED RED: caller-controlled intentId is the uniqueness key.
        // Without a trusted issuer binding semantic actions to one stable slot,
        // this contract cannot infer that two different IDs describe one action.
        bytes32 secondId = registry.submit(second, _sig(), _sig());
        _assert(secondId != firstId, "distinct caller slot unexpectedly aliased");
        _assert(
            registry.getRecord(secondId).status == ArioR63P256ConsumeRegistry.Status.PENDING,
            "expected-red second semantic payload was not accepted"
        );
    }

    function test_pendingIntentRetryCannotCreateAnotherAuthorization() public {
        bytes32 intent = keccak256("pending-intent-retry");
        bytes32 id = registry.submit(_request(intent), _sig(), _sig());
        bytes32 storedReceiptDigest = registry.receiptDigestFor(id);
        ArioR63P256ConsumeRegistry.Request memory retry = _request(intent);

        vm.expectRevert(ArioR63P256ConsumeRegistry.ActiveActionExists.selector);
        registry.submit(retry, _sig(), _sig());

        _assert(registry.activeActionId() == id, "retry replaced pending action");
        _assert(
            registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.PENDING, "retry changed pending status"
        );
        _assert(registry.latestSeq() == 1, "retry advanced sequence");
        _assert(registry.receiptDigestFor(id) == storedReceiptDigest, "retry changed receipt digest");
    }

    function test_founderCanVetoPending() public {
        ArioR63P256ConsumeRegistry.Request memory r = _request(keccak256("founder-pending-veto"));
        bytes32 id = registry.submit(r, _sig(), _sig());
        registry.vetoPending(id, ArioR63P256ConsumeRegistry.Actor.FOUNDER, _sig());
        _assert(registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.VETOED, "founder veto absent");
        _assert(registry.activeActionId() == bytes32(0), "founder veto left action active");
        _assert(registry.latestSeq() == 2, "founder veto head not advanced");
        vm.expectRevert(ArioR63P256ConsumeRegistry.ActionNotPending.selector);
        registry.complete(id, _sig());
    }

    function test_expiredApprovalCannotCompleteBeforeAbandonment() public {
        ArioR63P256ConsumeRegistry.Request memory r = _request(keccak256("expired-before-abandon"));
        bytes32 id = registry.submit(r, _sig(), _sig());
        vm.warp(uint256(r.validUntil) + 1);
        vm.expectRevert(ArioR63P256ConsumeRegistry.ApprovalExpired.selector);
        registry.complete(id, _sig());
        _assert(
            registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.PENDING, "expired receipt mutated status"
        );
        _assert(registry.latestSeq() == 1, "expired receipt advanced sequence");
        registry.abandonExpired(id);
        _assert(
            registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.ABANDONED,
            "expired approval not abandoned"
        );
        _assert(registry.latestSeq() == 2, "abandonment did not advance sequence");
    }

    function test_requestValidityRejectsPastAndBeyondOneDayAndAcceptsBoundary() public {
        ArioR63P256ConsumeRegistry.Request memory expired = _request(keccak256("already-expired"));
        expired.validUntil = uint64(block.timestamp);
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidValidity.selector);
        registry.submit(expired, _sig(), _sig());

        ArioR63P256ConsumeRegistry.Request memory tooFar = _request(keccak256("validity-too-far"));
        tooFar.validUntil = uint64(block.timestamp + registry.MAX_REQUEST_VALIDITY() + 1);
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidValidity.selector);
        registry.submit(tooFar, _sig(), _sig());

        ArioR63P256ConsumeRegistry.Request memory boundary = _request(keccak256("validity-boundary"));
        boundary.validUntil = uint64(block.timestamp + registry.MAX_REQUEST_VALIDITY());
        bytes32 id = registry.submit(boundary, _sig(), _sig());
        _assert(
            registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.PENDING,
            "exact one-day boundary rejected"
        );
    }

    function test_expiredActionIsAbandonedAndNotReusable() public {
        ArioR63P256ConsumeRegistry.Request memory r = _request(keccak256("expired"));
        bytes32 id = registry.submit(r, _sig(), _sig());
        vm.warp(uint256(r.validUntil) + 1);
        registry.abandonExpired(id);
        _assert(registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.ABANDONED, "not abandoned");
        vm.expectRevert(ArioR63P256ConsumeRegistry.ActionNotPending.selector);
        registry.complete(id, _sig());
        ArioR63P256ConsumeRegistry.Request memory retry = _request(r.intentId);
        // The retry must be otherwise valid so the single-use guard is the rejecting condition.
        // Avoid relying on a second block.timestamp read after vm.warp in this test transaction.
        retry.validUntil = r.validUntil + 3600;
        vm.expectRevert(ArioR63P256ConsumeRegistry.AlreadyConsumed.selector);
        registry.submit(retry, _sig(), _sig());
    }

    function test_sameIntentCannotBeReauthorizedWithChangedPayloadOrEpoch() public {
        bytes32 intent = keccak256("stable-intent");
        bytes32 id = registry.submit(_request(intent), _sig(), _sig());
        registry.complete(id, _sig());
        ArioR63P256ConsumeRegistry.Request memory changed = _request(intent);
        changed.epochId = keccak256("different-epoch");
        changed.payloadDigest = keccak256("different-payload");
        changed.policyDigest = keccak256("different-policy");
        vm.expectRevert(ArioR63P256ConsumeRegistry.AlreadyConsumed.selector);
        registry.submit(changed, _sig(), _sig());
    }

    function test_onePendingActionAndStaleSequenceHeadFailClosed() public {
        registry.submit(_request(keccak256("pending-one")), _sig(), _sig());
        ArioR63P256ConsumeRegistry.Request memory pendingTwo = _request(keccak256("pending-two"));
        vm.expectRevert(ArioR63P256ConsumeRegistry.ActiveActionExists.selector);
        registry.submit(pendingTwo, _sig(), _sig());
        ArioR63P256ConsumeRegistry another = _deploy();
        ArioR63P256ConsumeRegistry.Request memory bad = _request(keccak256("bad-sequence"));
        bad.expectedSeq = 9;
        vm.expectRevert(ArioR63P256ConsumeRegistry.SequenceMismatch.selector);
        another.submit(bad, _sig(), _sig());
        bad = _request(keccak256("bad-head"));
        bad.expectedSeq = 1;
        bad.previousHead = bytes32(uint256(123));
        vm.expectRevert(ArioR63P256ConsumeRegistry.HeadMismatch.selector);
        another.submit(bad, _sig(), _sig());
    }

    function test_precompileOutputMustBeExactlyWordOne() public {
        ArioR63P256ConsumeRegistry.Request memory wrongWord = _request(keccak256("wrong-word"));
        vm.store(PRECOMPILE, bytes32(0), bytes32(uint256(2)));
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidFounderSignature.selector);
        registry.submit(wrongWord, _sig(), _sig());
        _assert(registry.latestSeq() == 0, "bad result mutated state");

        ArioR63P256ConsumeRegistry.Request memory wrongLength = _request(keccak256("wrong-length"));
        vm.store(PRECOMPILE, bytes32(0), bytes32(uint256(3)));
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidFounderSignature.selector);
        registry.submit(wrongLength, _sig(), _sig());

        ArioR63P256ConsumeRegistry.Request memory emptyResult = _request(keccak256("empty-result"));
        vm.store(PRECOMPILE, bytes32(0), bytes32(uint256(0)));
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidFounderSignature.selector);
        registry.submit(emptyResult, _sig(), _sig());
        _assert(registry.latestSeq() == 0, "bad results mutated state");
    }

    function test_highSAndZeroScalarsFailClosed() public {
        ArioR63P256ConsumeRegistry.Request memory highSRequest = _request(keccak256("high-s"));
        ArioR63P256ConsumeRegistry.Request memory zeroRRequest = _request(keccak256("zero-r"));
        ArioR63P256ConsumeRegistry.Request memory zeroSRequest = _request(keccak256("zero-s"));
        bytes memory highS = abi.encodePacked(uint256(1), CURVE_N - 1);

        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidFounderSignature.selector);
        registry.submit(highSRequest, highS, _sig());
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidFounderSignature.selector);
        registry.submit(zeroRRequest, abi.encodePacked(uint256(0), uint256(1)), _sig());
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidFounderSignature.selector);
        registry.submit(zeroSRequest, abi.encodePacked(uint256(1), uint256(0)), _sig());
        _assert(registry.latestSeq() == 0, "bad signature mutated state");
    }

    function test_badReceiptLengthAndConflictingReceiptFailClosed() public {
        bytes32 id = registry.submit(_request(keccak256("bad-receipt")), _sig(), _sig());
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidSignatureLength.selector);
        registry.complete(id, bytes(""));
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidSignerReceipt.selector);
        registry.complete(id, abi.encodePacked(uint256(1), CURVE_N - 1));
        _assert(registry.getRecord(id).status == ArioR63P256ConsumeRegistry.Status.PENDING, "bad receipt mutated");
        registry.complete(id, _sig());
        vm.expectRevert(ArioR63P256ConsumeRegistry.ReceiptConflict.selector);
        registry.complete(id, abi.encodePacked(uint256(2), uint256(1)));
    }

    function test_requestDomainBindsChainAndContract() public {
        ArioR63P256ConsumeRegistry.Request memory r = _request(keccak256("domain"));
        bytes32 first = registry.requestDigest(r);
        vm.chainId(block.chainid + 1);
        bytes32 afterChainChange = registry.requestDigest(r);
        _assert(first != afterChainChange, "chain id not bound");
        ArioR63P256ConsumeRegistry another = _deploy();
        r.previousHead = another.latestHead();
        _assert(afterChainChange != another.requestDigest(r), "contract address not bound");
    }

    function test_constructorRejectsAliasedAndOffCurveKeys() public {
        vm.expectRevert(ArioR63P256ConsumeRegistry.KeysMustBeDistinct.selector);
        new ArioR63P256ConsumeRegistry(
            SCOPE,
            keccak256("alias"),
            ArioR63P256ConsumeRegistry.P256Key(FOUNDER_X, FOUNDER_Y),
            ArioR63P256ConsumeRegistry.P256Key(FOUNDER_X, FOUNDER_Y),
            ArioR63P256ConsumeRegistry.P256Key(SIGNER_X, SIGNER_Y)
        );
        vm.expectRevert(ArioR63P256ConsumeRegistry.InvalidPublicKey.selector);
        new ArioR63P256ConsumeRegistry(
            SCOPE,
            keccak256("off-curve"),
            ArioR63P256ConsumeRegistry.P256Key(1, 1),
            ArioR63P256ConsumeRegistry.P256Key(ARIO_X, ARIO_Y),
            ArioR63P256ConsumeRegistry.P256Key(SIGNER_X, SIGNER_Y)
        );
    }

    function test_constructorAllowsValidPointWithZeroX() public {
        ArioR63P256ConsumeRegistry configured = new ArioR63P256ConsumeRegistry(
            SCOPE,
            keccak256("zero-x-valid-point"),
            ArioR63P256ConsumeRegistry.P256Key(0, 0x66485c780e2f83d72433bd5d84a06bb6541c2af31dae871728bf856a174f93f4),
            ArioR63P256ConsumeRegistry.P256Key(ARIO_X, ARIO_Y),
            ArioR63P256ConsumeRegistry.P256Key(SIGNER_X, SIGNER_Y)
        );
        _assert(configured.founderX() == 0, "valid x=0 key rejected");
    }

    function _sig() private pure returns (bytes memory) {
        return abi.encodePacked(uint256(1), uint256(1));
    }

    function _request(bytes32 intent) private view returns (ArioR63P256ConsumeRegistry.Request memory r) {
        r = ArioR63P256ConsumeRegistry.Request({
            intentId: intent,
            epochId: keccak256("synthetic-epoch-1"),
            payloadDigest: keccak256(abi.encodePacked("payload:", intent)),
            policyDigest: keccak256("policy-fixture"),
            previousHead: registry.latestHead(),
            expectedSeq: registry.latestSeq() + 1,
            validUntil: uint64(block.timestamp + 3600),
            challenge: keccak256(abi.encodePacked("challenge:", intent)),
            decision: ArioR63P256ConsumeRegistry.Decision.APPROVE
        });
    }

    function _deploy() private returns (ArioR63P256ConsumeRegistry) {
        return new ArioR63P256ConsumeRegistry(
            SCOPE,
            DEPLOYMENT,
            ArioR63P256ConsumeRegistry.P256Key(FOUNDER_X, FOUNDER_Y),
            ArioR63P256ConsumeRegistry.P256Key(ARIO_X, ARIO_Y),
            ArioR63P256ConsumeRegistry.P256Key(SIGNER_X, SIGNER_Y)
        );
    }

    function _assert(bool condition, string memory message) private pure {
        require(condition, message);
    }
}
