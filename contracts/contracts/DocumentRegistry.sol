// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title DocumentRegistry
 * @notice Privacy-preserving cryptographic document commitment registry for ChainVerify AI.
 * @dev Stores only opaque document keys (bytes32) and salted SHA-256 commitments (bytes32).
 *      No personally identifiable information or raw document contents are ever stored on-chain.
 */
contract DocumentRegistry is AccessControl, Pausable, ReentrancyGuard {
    bytes32 public constant REGISTRAR_ROLE = keccak256("REGISTRAR_ROLE");
    bytes32 public constant PAUSER_ROLE = keccak256("PAUSER_ROLE");

    struct IssuerRecord {
        bool authorized;
        bytes32 orgIdHash;
        uint64 authorizedAt;
        uint64 revokedAt;
    }

    struct DocumentRecord {
        bytes32 commitment;
        address issuer;
        uint64 issuedAt;
        uint64 revokedAt;
        bool revoked;
        bytes32 revocationReasonHash;
    }

    mapping(address => IssuerRecord) private _issuers;
    mapping(bytes32 => DocumentRecord) private _documents;

    uint256 public totalDocumentsRegistered;
    uint256 public totalDocumentsRevoked;

    event IssuerAuthorized(
        address indexed issuer,
        bytes32 indexed orgIdHash,
        address indexed authorizedBy,
        uint64 timestamp
    );

    event IssuerRevoked(
        address indexed issuer,
        address indexed revokedBy,
        uint64 timestamp
    );

    event DocumentRegistered(
        bytes32 indexed documentKey,
        bytes32 indexed commitment,
        address indexed issuer,
        uint64 issuedAt
    );

    event DocumentRevoked(
        bytes32 indexed documentKey,
        address indexed revokedBy,
        bytes32 reasonHash,
        uint64 revokedAt
    );

    error ZeroAddress();
    error InvalidDocumentKey();
    error InvalidCommitment();
    error InvalidOrgHash();
    error IssuerAlreadyAuthorized(address issuer);
    error IssuerNotAuthorized(address issuer);
    error DocumentAlreadyExists(bytes32 documentKey);
    error DocumentNotFound(bytes32 documentKey);
    error DocumentAlreadyRevoked(bytes32 documentKey);
    error UnauthorizedRevocation(address caller, bytes32 documentKey);

    /**
     * @param admin Multisig or governance administrator granted DEFAULT_ADMIN_ROLE, REGISTRAR_ROLE, and PAUSER_ROLE.
     */
    constructor(address admin) {
        if (admin == address(0)) revert ZeroAddress();
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(REGISTRAR_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
    }

    /**
     * @notice Authorize an institutional issuer wallet after off-chain KYB verification.
     * @param issuer Ethereum address of the verified issuer.
     * @param orgIdHash Opaque keccak256 hash of the organization's UUID.
     */
    function authorizeIssuer(
        address issuer,
        bytes32 orgIdHash
    ) external onlyRole(REGISTRAR_ROLE) whenNotPaused {
        if (issuer == address(0)) revert ZeroAddress();
        if (orgIdHash == bytes32(0)) revert InvalidOrgHash();
        if (_issuers[issuer].authorized) revert IssuerAlreadyAuthorized(issuer);

        uint64 nowTs = uint64(block.timestamp);
        _issuers[issuer] = IssuerRecord({
            authorized: true,
            orgIdHash: orgIdHash,
            authorizedAt: nowTs,
            revokedAt: 0
        });

        emit IssuerAuthorized(issuer, orgIdHash, msg.sender, nowTs);
    }

    /**
     * @notice Revoke an issuer's authorization to register new documents.
     * @param issuer Ethereum address of the issuer to revoke.
     */
    function revokeIssuer(address issuer) external onlyRole(REGISTRAR_ROLE) {
        if (issuer == address(0)) revert ZeroAddress();
        if (!_issuers[issuer].authorized) revert IssuerNotAuthorized(issuer);

        uint64 nowTs = uint64(block.timestamp);
        _issuers[issuer].authorized = false;
        _issuers[issuer].revokedAt = nowTs;

        emit IssuerRevoked(issuer, msg.sender, nowTs);
    }

    /**
     * @notice Register a new document cryptographic commitment on-chain.
     * @param documentKey Opaque bytes32 identifier (keccak256 of public document ID).
     * @param commitment Salted SHA-256 document commitment (bytes32).
     */
    function registerDocument(
        bytes32 documentKey,
        bytes32 commitment
    ) external whenNotPaused nonReentrant {
        if (!_issuers[msg.sender].authorized) revert IssuerNotAuthorized(msg.sender);
        if (documentKey == bytes32(0)) revert InvalidDocumentKey();
        if (commitment == bytes32(0)) revert InvalidCommitment();
        if (_documents[documentKey].issuedAt != 0) revert DocumentAlreadyExists(documentKey);

        uint64 nowTs = uint64(block.timestamp);
        _documents[documentKey] = DocumentRecord({
            commitment: commitment,
            issuer: msg.sender,
            issuedAt: nowTs,
            revokedAt: 0,
            revoked: false,
            revocationReasonHash: bytes32(0)
        });

        unchecked {
            totalDocumentsRegistered += 1;
        }

        emit DocumentRegistered(documentKey, commitment, msg.sender, nowTs);
    }

    /**
     * @notice Revoke a previously registered document. Does not erase the original registration record.
     * @param documentKey Opaque bytes32 document identifier.
     * @param reasonHash Opaque hash of the revocation reason for auditability without PII exposure.
     */
    function revokeDocument(
        bytes32 documentKey,
        bytes32 reasonHash
    ) external whenNotPaused nonReentrant {
        DocumentRecord storage doc = _documents[documentKey];
        if (doc.issuedAt == 0) revert DocumentNotFound(documentKey);
        if (doc.revoked) revert DocumentAlreadyRevoked(documentKey);

        bool isOriginalAuthorizedIssuer = (doc.issuer == msg.sender && _issuers[msg.sender].authorized);
        bool isGovernance = hasRole(REGISTRAR_ROLE, msg.sender) || hasRole(DEFAULT_ADMIN_ROLE, msg.sender);
        if (!isOriginalAuthorizedIssuer && !isGovernance) {
            revert UnauthorizedRevocation(msg.sender, documentKey);
        }

        uint64 nowTs = uint64(block.timestamp);
        doc.revoked = true;
        doc.revokedAt = nowTs;
        doc.revocationReasonHash = reasonHash;

        unchecked {
            totalDocumentsRevoked += 1;
        }

        emit DocumentRevoked(documentKey, msg.sender, reasonHash, nowTs);
    }

    /**
     * @notice Verify a document key and cryptographic commitment against on-chain state.
     * @param documentKey Opaque bytes32 document identifier.
     * @param commitment Expected salted SHA-256 commitment.
     * @return valid True only if document exists, is not revoked, and commitment matches.
     * @return exists Whether the document key has been registered.
     * @return revoked Whether the document has been revoked.
     * @return issuer Address that registered the document.
     * @return issuedAt Block timestamp of issuance.
     * @return revokedAt Block timestamp of revocation (0 if active).
     */
    function verifyDocument(
        bytes32 documentKey,
        bytes32 commitment
    )
        external
        view
        returns (
            bool valid,
            bool exists,
            bool revoked,
            address issuer,
            uint64 issuedAt,
            uint64 revokedAt
        )
    {
        DocumentRecord storage doc = _documents[documentKey];
        exists = doc.issuedAt != 0;
        revoked = doc.revoked;
        issuer = doc.issuer;
        issuedAt = doc.issuedAt;
        revokedAt = doc.revokedAt;
        valid = exists && !revoked && commitment != bytes32(0) && doc.commitment == commitment;
    }

    /**
     * @notice Retrieve full on-chain metadata for a registered document.
     */
    function getDocument(bytes32 documentKey) external view returns (DocumentRecord memory) {
        return _documents[documentKey];
    }

    /**
     * @notice Check whether an issuer address is currently authorized.
     */
    function isAuthorizedIssuer(address issuer) external view returns (bool) {
        return _issuers[issuer].authorized;
    }

    /**
     * @notice Retrieve full issuer authorization metadata.
     */
    function getIssuer(address issuer) external view returns (IssuerRecord memory) {
        return _issuers[issuer];
    }

    /**
     * @notice Emergency pause of state-changing issuer/document operations.
     */
    function pause() external onlyRole(PAUSER_ROLE) {
        _pause();
    }

    /**
     * @notice Unpause contract operations.
     */
    function unpause() external onlyRole(PAUSER_ROLE) {
        _unpause();
    }
}
