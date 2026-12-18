import { expect } from "chai";
import { ethers } from "hardhat";
import { loadFixture } from "@nomicfoundation/hardhat-toolbox/network-helpers";

describe("DocumentRegistry", function () {
  async function deployRegistryFixture() {
    const [admin, registrar, issuer1, issuer2, attacker, pauser] = await ethers.getSigners();
    const DocumentRegistry = await ethers.getContractFactory("DocumentRegistry");
    const registry = await DocumentRegistry.deploy(admin.address);
    await registry.waitForDeployment();

    const REGISTRAR_ROLE = await registry.REGISTRAR_ROLE();
    const PAUSER_ROLE = await registry.PAUSER_ROLE();
    await registry.connect(admin).grantRole(REGISTRAR_ROLE, registrar.address);
    await registry.connect(admin).grantRole(PAUSER_ROLE, pauser.address);

    const orgIdHash = ethers.keccak256(ethers.toUtf8Bytes("org-university-001"));
    const docKey1 = ethers.keccak256(ethers.toUtf8Bytes("CV-2026-000001"));
    const docKey2 = ethers.keccak256(ethers.toUtf8Bytes("CV-2026-000002"));
    const commitment1 = ethers.keccak256(ethers.toUtf8Bytes("salted-sha256-commitment-1"));
    const commitment2 = ethers.keccak256(ethers.toUtf8Bytes("salted-sha256-commitment-2"));
    const reasonHash = ethers.keccak256(ethers.toUtf8Bytes("data-correction-requested"));

    return {
      registry,
      admin,
      registrar,
      issuer1,
      issuer2,
      attacker,
      pauser,
      orgIdHash,
      docKey1,
      docKey2,
      commitment1,
      commitment2,
      reasonHash,
    };
  }

  describe("Issuer Authorization", function () {
    it("allows registrar to authorize and revoke an issuer", async function () {
      const { registry, registrar, issuer1, orgIdHash } = await loadFixture(deployRegistryFixture);

      await expect(registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash))
        .to.emit(registry, "IssuerAuthorized");

      expect(await registry.isAuthorizedIssuer(issuer1.address)).to.equal(true);

      await expect(registry.connect(registrar).revokeIssuer(issuer1.address))
        .to.emit(registry, "IssuerRevoked");

      expect(await registry.isAuthorizedIssuer(issuer1.address)).to.equal(false);
    });

    it("rejects unauthorized callers trying to authorize an issuer", async function () {
      const { registry, attacker, issuer1, orgIdHash } = await loadFixture(deployRegistryFixture);

      await expect(
        registry.connect(attacker).authorizeIssuer(issuer1.address, orgIdHash)
      ).to.be.reverted;
    });

    it("rejects zero address and duplicate issuer authorization", async function () {
      const { registry, registrar, issuer1, orgIdHash } = await loadFixture(deployRegistryFixture);

      await expect(
        registry.connect(registrar).authorizeIssuer(ethers.ZeroAddress, orgIdHash)
      ).to.be.revertedWithCustomError(registry, "ZeroAddress");

      await registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash);
      await expect(
        registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash)
      ).to.be.revertedWithCustomError(registry, "IssuerAlreadyAuthorized");
    });
  });

  describe("Document Registration & Verification", function () {
    it("registers a document from an authorized issuer and verifies it", async function () {
      const { registry, registrar, issuer1, orgIdHash, docKey1, commitment1 } =
        await loadFixture(deployRegistryFixture);

      await registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash);

      await expect(registry.connect(issuer1).registerDocument(docKey1, commitment1))
        .to.emit(registry, "DocumentRegistered");

      expect(await registry.totalDocumentsRegistered()).to.equal(1n);

      const [valid, exists, revoked, issuer, issuedAt, revokedAt] =
        await registry.verifyDocument(docKey1, commitment1);

      expect(valid).to.equal(true);
      expect(exists).to.equal(true);
      expect(revoked).to.equal(false);
      expect(issuer).to.equal(issuer1.address);
      expect(issuedAt).to.be.greaterThan(0n);
      expect(revokedAt).to.equal(0n);
    });

    it("rejects registration from unauthorized issuer", async function () {
      const { registry, attacker, docKey1, commitment1 } = await loadFixture(deployRegistryFixture);

      await expect(
        registry.connect(attacker).registerDocument(docKey1, commitment1)
      ).to.be.revertedWithCustomError(registry, "IssuerNotAuthorized");
    });

    it("rejects duplicate document registration", async function () {
      const { registry, registrar, issuer1, orgIdHash, docKey1, commitment1, commitment2 } =
        await loadFixture(deployRegistryFixture);

      await registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash);
      await registry.connect(issuer1).registerDocument(docKey1, commitment1);

      await expect(
        registry.connect(issuer1).registerDocument(docKey1, commitment2)
      ).to.be.revertedWithCustomError(registry, "DocumentAlreadyExists");
    });

    it("returns valid=false for wrong commitment or unknown document", async function () {
      const { registry, registrar, issuer1, orgIdHash, docKey1, docKey2, commitment1, commitment2 } =
        await loadFixture(deployRegistryFixture);

      await registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash);
      await registry.connect(issuer1).registerDocument(docKey1, commitment1);

      const [validWrong, existsWrong] = await registry.verifyDocument(docKey1, commitment2);
      expect(validWrong).to.equal(false);
      expect(existsWrong).to.equal(true);

      const [validMissing, existsMissing] = await registry.verifyDocument(docKey2, commitment1);
      expect(validMissing).to.equal(false);
      expect(existsMissing).to.equal(false);
    });
  });

  describe("Document Revocation", function () {
    it("allows authorized original issuer to revoke a document without deleting issuance record", async function () {
      const { registry, registrar, issuer1, orgIdHash, docKey1, commitment1, reasonHash } =
        await loadFixture(deployRegistryFixture);

      await registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash);
      await registry.connect(issuer1).registerDocument(docKey1, commitment1);

      await expect(registry.connect(issuer1).revokeDocument(docKey1, reasonHash))
        .to.emit(registry, "DocumentRevoked");

      const [valid, exists, revoked, issuer, issuedAt, revokedAt] =
        await registry.verifyDocument(docKey1, commitment1);

      expect(valid).to.equal(false);
      expect(exists).to.equal(true);
      expect(revoked).to.equal(true);
      expect(issuer).to.equal(issuer1.address);
      expect(issuedAt).to.be.greaterThan(0n);
      expect(revokedAt).to.be.greaterThan(0n);
      expect(await registry.totalDocumentsRevoked()).to.equal(1n);
    });

    it("rejects revocation from unauthorized actors and duplicate revocations", async function () {
      const { registry, registrar, issuer1, issuer2, attacker, orgIdHash, docKey1, commitment1, reasonHash } =
        await loadFixture(deployRegistryFixture);

      await registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash);
      await registry.connect(registrar).authorizeIssuer(issuer2.address, orgIdHash);
      await registry.connect(issuer1).registerDocument(docKey1, commitment1);

      await expect(
        registry.connect(attacker).revokeDocument(docKey1, reasonHash)
      ).to.be.revertedWithCustomError(registry, "UnauthorizedRevocation");

      await expect(
        registry.connect(issuer2).revokeDocument(docKey1, reasonHash)
      ).to.be.revertedWithCustomError(registry, "UnauthorizedRevocation");

      await registry.connect(issuer1).revokeDocument(docKey1, reasonHash);
      await expect(
        registry.connect(issuer1).revokeDocument(docKey1, reasonHash)
      ).to.be.revertedWithCustomError(registry, "DocumentAlreadyRevoked");
    });
  });

  describe("Emergency Pause", function () {
    it("blocks state-changing operations when paused and resumes when unpaused", async function () {
      const { registry, registrar, issuer1, pauser, orgIdHash, docKey1, commitment1 } =
        await loadFixture(deployRegistryFixture);

      await registry.connect(registrar).authorizeIssuer(issuer1.address, orgIdHash);
      await registry.connect(pauser).pause();

      await expect(
        registry.connect(issuer1).registerDocument(docKey1, commitment1)
      ).to.be.reverted;

      await registry.connect(pauser).unpause();
      await expect(registry.connect(issuer1).registerDocument(docKey1, commitment1))
        .to.emit(registry, "DocumentRegistered");
    });
  });
});
