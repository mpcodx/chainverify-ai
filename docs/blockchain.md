# ChainVerify AI Blockchain Guide

## Smart Contract: `DocumentRegistry.sol`

Built with Solidity `^0.8.24` and OpenZeppelin (`AccessControl`, `Pausable`, `ReentrancyGuard`):
- **Roles**:
  - `DEFAULT_ADMIN_ROLE`: Multisig/platform governance role managing admin and registrar roles.
  - `REGISTRAR_ROLE`: Backend governance role that authorizes/revokes institutional issuer addresses after KYB approval.
- **Core Functions**:
  - `authorizeIssuer(address issuer, bytes32 orgIdHash)`
  - `revokeIssuer(address issuer)`
  - `registerDocument(bytes32 documentKey, bytes32 commitment)`
  - `revokeDocument(bytes32 documentKey, bytes32 reasonHash)`
  - `verifyDocument(bytes32 documentKey, bytes32 commitment)`
  - `isAuthorizedIssuer(address issuer)`
  - `pause()` / `unpause()`

## Local Development (Anvil / Hardhat)

```bash
cd contracts
npm install
npx hardhat test
npx hardhat node # or anvil
npx hardhat run scripts/deploy.ts --network localhost
```

## Ethereum Sepolia Testnet

Set `SEPOLIA_RPC_URL` and `SEPOLIA_DEPLOYER_PRIVATE_KEY` in `.env` (never commit `.env`), then:

```bash
cd contracts
npx hardhat run scripts/deploy.ts --network sepolia
```

Update `DOCUMENT_REGISTRY_ADDRESS`, `BLOCKCHAIN_RPC_URL`, and `BLOCKCHAIN_CHAIN_ID=11155111` in `.env`.
