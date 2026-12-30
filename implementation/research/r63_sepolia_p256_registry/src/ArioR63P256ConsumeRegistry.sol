// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/// @notice R63 research-only P-256 consume registry. No owner, upgrade, withdrawal or signer call.
contract ArioR63P256ConsumeRegistry {
    address private constant P256_VERIFY = address(0x100);
    uint256 private constant P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff;
    uint256 private constant A = 0xffffffff00000001000000000000000000000000fffffffffffffffffffffffc;
    uint256 private constant B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b;
    uint256 private constant N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551;
    uint256 private constant HALF_N = 0x7fffffff800000007fffffffffffffffde737d56d38bcf4279dce5617e3192a8;
    uint256 public constant MAX_REQUEST_VALIDITY = 1 days;

    bytes32 private constant GENESIS = keccak256("ARIO_R63_P256_GENESIS_V1");
    bytes32 private constant ACTION = keccak256("ARIO_R63_P256_ACTION_ID_V1");
    bytes32 private constant REQUEST = keccak256("ARIO_R63_P256_REQUEST_V1");
    bytes32 private constant HEAD = keccak256("ARIO_R63_P256_HEAD_V1");
    bytes32 private constant VETO = keccak256("ARIO_R63_P256_VETO_V1");
    bytes32 private constant ABANDON = keccak256("ARIO_R63_P256_ABANDON_V1");
    bytes32 private constant RECEIPT = keccak256("ARIO_R63_P256_RECEIPT_V1");
    bytes32 private constant COMPLETE = keccak256("ARIO_R63_P256_COMPLETE_V1");

    enum Decision {
        APPROVE,
        ARIO_VETO
    }
    enum Actor {
        FOUNDER,
        ARIO
    }
    enum Status {
        NONE,
        PENDING,
        VETOED,
        COMPLETE,
        ABANDONED
    }

    struct P256Key {
        uint256 x;
        uint256 y;
    }

    struct Request {
        bytes32 intentId;
        bytes32 epochId;
        bytes32 payloadDigest;
        bytes32 policyDigest;
        bytes32 previousHead;
        uint64 expectedSeq;
        uint64 validUntil;
        bytes32 challenge;
        Decision decision;
    }

    struct Record {
        Status status;
        uint64 consumeSeq;
        uint64 finalSeq;
        uint64 validUntil;
        bytes32 requestDigest;
        bytes32 approvalHead;
        bytes32 finalHead;
        uint256 receiptR;
        uint256 receiptS;
    }

    error InvalidConfiguration();
    error InvalidPublicKey();
    error KeysMustBeDistinct();
    error InvalidRequest();
    error ActiveActionExists();
    error SequenceMismatch();
    error HeadMismatch();
    error InvalidValidity();
    error AlreadyConsumed();
    error UnexpectedFounderSignature();
    error InvalidFounderSignature();
    error InvalidArioSignature();
    error ActionNotPending();
    error InvalidVetoSignature();
    error ApprovalExpired();
    error ApprovalNotExpired();
    error InvalidSignatureLength();
    error InvalidSignerReceipt();
    error ReceiptConflict();
    error UnknownAction();

    bytes32 public immutable scopeId;
    bytes32 public immutable deploymentId;
    bytes32 public immutable signerKeyPin;
    uint256 public immutable founderX;
    uint256 public immutable founderY;
    uint256 public immutable arioX;
    uint256 public immutable arioY;
    uint256 public immutable signerX;
    uint256 public immutable signerY;

    uint64 public latestSeq;
    bytes32 public latestHead;
    bytes32 public activeActionId;
    mapping(bytes32 => bool) public usedActionIds;
    mapping(bytes32 => Record) private records;

    event ActionConsumed(
        bytes32 indexed actionId,
        bytes32 indexed intentId,
        Status status,
        uint64 sequence,
        bytes32 requestDigest,
        bytes32 head
    );
    event PendingVetoed(bytes32 indexed actionId, Actor indexed actor, uint64 sequence, bytes32 head);
    event PendingAbandoned(bytes32 indexed actionId, uint64 sequence, bytes32 head);
    event ActionCompleted(
        bytes32 indexed actionId, uint64 sequence, bytes32 receiptDigest, uint256 r, uint256 s, bytes32 head
    );

    constructor(
        bytes32 scopeId_,
        bytes32 deploymentId_,
        P256Key memory founderKey,
        P256Key memory arioKey,
        P256Key memory signerKey
    ) {
        if (scopeId_ == bytes32(0) || deploymentId_ == bytes32(0)) {
            revert InvalidConfiguration();
        }
        if (!_isOnCurve(founderKey) || !_isOnCurve(arioKey) || !_isOnCurve(signerKey)) {
            revert InvalidPublicKey();
        }
        if (_sameKey(founderKey, arioKey) || _sameKey(founderKey, signerKey) || _sameKey(arioKey, signerKey)) {
            revert KeysMustBeDistinct();
        }

        scopeId = scopeId_;
        deploymentId = deploymentId_;
        founderX = founderKey.x;
        founderY = founderKey.y;
        arioX = arioKey.x;
        arioY = arioKey.y;
        signerX = signerKey.x;
        signerY = signerKey.y;
        // This is SHA256(abi.encode(uint256 qx, uint256 qy)), not DER-SPKI.
        signerKeyPin = sha256(abi.encode(signerKey.x, signerKey.y));
        latestHead = sha256(
            abi.encode(
                GENESIS,
                block.chainid,
                address(this),
                scopeId_,
                deploymentId_,
                founderKey.x,
                founderKey.y,
                arioKey.x,
                arioKey.y,
                signerKeyPin
            )
        );
    }

    function actionIdFor(bytes32 intentId) public view returns (bytes32) {
        return sha256(abi.encode(ACTION, scopeId, deploymentId, intentId));
    }

    function requestDigest(Request calldata r) public view returns (bytes32) {
        bytes32 actionId = actionIdFor(r.intentId);
        return sha256(
            abi.encode(
                REQUEST,
                block.chainid,
                address(this),
                scopeId,
                deploymentId,
                actionId,
                r.intentId,
                r.epochId,
                signerKeyPin,
                r.payloadDigest,
                r.policyDigest,
                r.previousHead,
                r.expectedSeq,
                r.validUntil,
                r.challenge,
                uint8(r.decision)
            )
        );
    }

    /// @notice APPROVE requires both configured P-256 approvals. Ario veto requires Ario only.
    /// @dev Anyone can relay the exact pre-signed request; the relayer has no vote.
    function submit(Request calldata r, bytes calldata founderSig, bytes calldata arioSig)
        external
        returns (bytes32 actionId)
    {
        if (activeActionId != bytes32(0)) revert ActiveActionExists();
        if (r.intentId == 0 || r.epochId == 0 || r.payloadDigest == 0 || r.policyDigest == 0 || r.challenge == 0) {
            revert InvalidRequest();
        }
        if (r.expectedSeq != latestSeq + 1) revert SequenceMismatch();
        if (r.previousHead != latestHead) revert HeadMismatch();
        if (r.validUntil <= block.timestamp || r.validUntil > block.timestamp + MAX_REQUEST_VALIDITY) {
            revert InvalidValidity();
        }
        actionId = actionIdFor(r.intentId);
        if (usedActionIds[actionId]) revert AlreadyConsumed();
        bytes32 digest = requestDigest(r);
        Status status;

        if (r.decision == Decision.ARIO_VETO) {
            if (founderSig.length != 0) revert UnexpectedFounderSignature();
            if (!_verifyP256(arioX, arioY, digest, arioSig)) revert InvalidArioSignature();
            status = Status.VETOED;
        } else {
            if (!_verifyP256(founderX, founderY, digest, founderSig)) revert InvalidFounderSignature();
            if (!_verifyP256(arioX, arioY, digest, arioSig)) revert InvalidArioSignature();
            status = Status.PENDING;
        }

        usedActionIds[actionId] = true;
        bytes32 head = _advanceHead(actionId, digest, r.expectedSeq, status);
        Record storage rec = records[actionId];
        rec.status = status;
        rec.consumeSeq = r.expectedSeq;
        rec.validUntil = r.validUntil;
        rec.requestDigest = digest;
        rec.approvalHead = head;
        if (status == Status.PENDING) {
            activeActionId = actionId;
        } else {
            rec.finalSeq = r.expectedSeq;
            rec.finalHead = head;
        }
        emit ActionConsumed(actionId, r.intentId, status, r.expectedSeq, digest, head);
    }

    /// @notice Either role may veto a pending action; this can revoke but never authorize.
    function vetoPending(bytes32 actionId, Actor actor, bytes calldata signature) external {
        Record storage rec = records[actionId];
        if (rec.status != Status.PENDING || activeActionId != actionId) revert ActionNotPending();
        uint64 seq = latestSeq + 1;
        bytes32 digest = sha256(
            abi.encode(
                VETO,
                block.chainid,
                address(this),
                scopeId,
                deploymentId,
                actionId,
                rec.requestDigest,
                latestHead,
                seq,
                uint8(actor)
            )
        );
        bool valid = actor == Actor.FOUNDER
            ? _verifyP256(founderX, founderY, digest, signature)
            : _verifyP256(arioX, arioY, digest, signature);
        if (!valid) revert InvalidVetoSignature();
        bytes32 head = _advanceHead(actionId, digest, seq, Status.VETOED);
        rec.status = Status.VETOED;
        rec.finalSeq = seq;
        rec.finalHead = head;
        activeActionId = bytes32(0);
        emit PendingVetoed(actionId, actor, seq, head);
    }

    /// @notice Anyone may abandon an expired action. It stays consumed and cannot be reopened.
    function abandonExpired(bytes32 actionId) external {
        Record storage rec = records[actionId];
        if (rec.status != Status.PENDING || activeActionId != actionId) revert ActionNotPending();
        if (block.timestamp <= rec.validUntil) revert ApprovalNotExpired();
        uint64 seq = latestSeq + 1;
        bytes32 digest = sha256(
            abi.encode(
                ABANDON,
                block.chainid,
                address(this),
                scopeId,
                deploymentId,
                actionId,
                rec.requestDigest,
                latestHead,
                seq,
                rec.validUntil
            )
        );
        bytes32 head = _advanceHead(actionId, digest, seq, Status.ABANDONED);
        rec.status = Status.ABANDONED;
        rec.finalSeq = seq;
        rec.finalHead = head;
        activeActionId = bytes32(0);
        emit PendingAbandoned(actionId, seq, head);
    }

    /// @notice Store one receipt signature from the immutable native P-256 signer pin.
    function complete(bytes32 actionId, bytes calldata signature) external returns (bool) {
        Record storage rec = records[actionId];
        (uint256 r, uint256 s) = _signatureParts(signature);
        if (rec.status == Status.COMPLETE) {
            if (r != rec.receiptR || s != rec.receiptS) revert ReceiptConflict();
            return true;
        }
        if (rec.status != Status.PENDING || activeActionId != actionId) revert ActionNotPending();
        if (block.timestamp > rec.validUntil) revert ApprovalExpired();
        bytes32 digest = receiptDigestFor(actionId);
        if (!_verifyP256(signerX, signerY, digest, signature)) revert InvalidSignerReceipt();

        uint64 seq = latestSeq + 1;
        bytes32 sigHash = sha256(signature);
        bytes32 completionDigest = sha256(abi.encode(COMPLETE, digest, sigHash));
        bytes32 head = _advanceHead(actionId, completionDigest, seq, Status.COMPLETE);
        rec.status = Status.COMPLETE;
        rec.finalSeq = seq;
        rec.finalHead = head;
        rec.receiptR = r;
        rec.receiptS = s;
        activeActionId = bytes32(0);
        emit ActionCompleted(actionId, seq, digest, r, s, head);
        return true;
    }

    function receiptDigestFor(bytes32 actionId) public view returns (bytes32) {
        Record storage rec = records[actionId];
        if (rec.status == Status.NONE) revert UnknownAction();
        return sha256(
            abi.encode(
                RECEIPT,
                block.chainid,
                address(this),
                scopeId,
                deploymentId,
                actionId,
                rec.requestDigest,
                rec.consumeSeq,
                rec.approvalHead,
                signerKeyPin
            )
        );
    }

    function getRecord(bytes32 actionId) external view returns (Record memory) {
        return records[actionId];
    }

    function _advanceHead(bytes32 actionId, bytes32 eventDigest, uint64 seq, Status status)
        private
        returns (bytes32 head)
    {
        head = sha256(abi.encode(HEAD, latestHead, actionId, eventDigest, seq, uint8(status)));
        latestSeq = seq;
        latestHead = head;
    }

    function _verifyP256(uint256 qx, uint256 qy, bytes32 digest, bytes calldata signature) private view returns (bool) {
        if (signature.length != 64) return false;
        uint256 r;
        uint256 s;
        assembly ("memory-safe") {
            r := calldataload(signature.offset)
            s := calldataload(add(signature.offset, 32))
        }
        // Ario uses low-S as a canonical policy stricter than EIP-7951 itself.
        if (r == 0 || r >= N || s == 0 || s > HALF_N) return false;
        bytes memory input = abi.encodePacked(digest, r, s, qx, qy);
        (bool ok, bytes memory output) = P256_VERIFY.staticcall(input);
        if (!ok || output.length != 32) return false;
        uint256 result;
        assembly ("memory-safe") { result := mload(add(output, 32)) }
        return result == 1;
    }

    function _signatureParts(bytes calldata signature) private pure returns (uint256 r, uint256 s) {
        if (signature.length != 64) revert InvalidSignatureLength();
        assembly ("memory-safe") {
            r := calldataload(signature.offset)
            s := calldataload(add(signature.offset, 32))
        }
    }

    function _isOnCurve(P256Key memory key) private pure returns (bool) {
        if ((key.x == 0 && key.y == 0) || key.x >= P || key.y >= P) return false;
        uint256 lhs = mulmod(key.y, key.y, P);
        uint256 x2 = mulmod(key.x, key.x, P);
        uint256 x3 = mulmod(x2, key.x, P);
        uint256 rhs = addmod(addmod(x3, mulmod(A, key.x, P), P), B, P);
        return lhs == rhs;
    }

    function _sameKey(P256Key memory a, P256Key memory b) private pure returns (bool) {
        return a.x == b.x && a.y == b.y;
    }
}
