import { ethers, network } from "hardhat";
import * as fs from "fs";
import * as path from "path";

async function main() {
  const [deployer] = await ethers.getSigners();
  const adminAddress = process.env.REGISTRY_ADMIN_ADDRESS || deployer.address;

  console.log(`Deploying DocumentRegistry on network=${network.name} (chainId=${network.config.chainId})`);
  console.log(`Deployer: ${deployer.address}`);
  console.log(`Admin:    ${adminAddress}`);

  const DocumentRegistry = await ethers.getContractFactory("DocumentRegistry");
  const registry = await DocumentRegistry.deploy(adminAddress);
  await registry.waitForDeployment();

  const address = await registry.getAddress();
  console.log(`DocumentRegistry deployed to: ${address}`);

  // If running locally on Hardhat/Anvil, authorize deployer as a convenience issuer for initial dev
  if (network.name === "localhost" || network.name === "hardhat") {
    const devOrgHash = ethers.keccak256(ethers.toUtf8Bytes("00000000-0000-0000-0000-000000000001"));
    const tx = await registry.authorizeIssuer(deployer.address, devOrgHash);
    await tx.wait();
    console.log(`Authorized local dev issuer: ${deployer.address}`);
  }

  // Export deployment artifact & ABI for backend consumption
  const artifactPath = path.resolve(
    __dirname,
    "../artifacts/contracts/DocumentRegistry.sol/DocumentRegistry.json"
  );
  if (fs.existsSync(artifactPath)) {
    const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf-8"));
    const backendAbiDir = path.resolve(__dirname, "../../backend/app/blockchain/abi");
    fs.mkdirSync(backendAbiDir, { recursive: true });
    fs.writeFileSync(
      path.join(backendAbiDir, "DocumentRegistry.json"),
      JSON.stringify({ abi: artifact.abi, contractName: "DocumentRegistry" }, null, 2)
    );
    fs.writeFileSync(
      path.join(backendAbiDir, `deployment-${network.name}.json`),
      JSON.stringify(
        {
          network: network.name,
          chainId: network.config.chainId,
          address,
          adminAddress,
          deployedAt: new Date().toISOString(),
        },
        null,
        2
      )
    );
    console.log(`Exported ABI and deployment metadata to ${backendAbiDir}`);
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
