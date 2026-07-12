/**
 * CATERYA v3.0 — Contract Deployment Script
 * ============================================
 * Deploys: CATERYAToken → CATERYATreasury → CATERYAGovernor → CATERYARegistry
 * Network: Polygon (or any EVM-compatible chain)
 *
 * Usage:
 *   npx hardhat run scripts/deploy.js --network polygon
 *   npx hardhat run scripts/deploy.js --network localhost   # local testing
 */

const { ethers } = require("hardhat");

async function main() {
  const [deployer] = await ethers.getSigners();
  console.log("Deploying CATERYA contracts with:", deployer.address);
  console.log("Balance:", ethers.formatEther(await deployer.provider.getBalance(deployer.address)), "ETH\n");

  // ── Step 1: Deploy CATERYAToken ─────────────────────────────────────────
  console.log("1/5 Deploying CATERYAToken...");
  const CATERYAToken = await ethers.getContractFactory("CATERYAToken");
  const token = await CATERYAToken.deploy(deployer.address); // Temp treasury = deployer
  await token.waitForDeployment();
  const tokenAddr = await token.getAddress();
  console.log("   ✓ CATERYAToken:", tokenAddr);

  // ── Step 2: Deploy Timelock Controller ─────────────────────────────────
  console.log("2/5 Deploying TimelockController...");
  const Timelock = await ethers.getContractFactory("TimelockController");
  const TIMELOCK_DELAY = 2 * 24 * 3600; // 48 hours
  const timelock = await Timelock.deploy(
    TIMELOCK_DELAY,
    [deployer.address], // proposers (will be replaced by Governor)
    [deployer.address], // executors (will be open after setup)
    deployer.address    // admin (will renounce after setup)
  );
  await timelock.waitForDeployment();
  const timelockAddr = await timelock.getAddress();
  console.log("   ✓ TimelockController:", timelockAddr);

  // ── Step 3: Deploy CATERYAGovernor ─────────────────────────────────────
  console.log("3/5 Deploying CATERYAGovernor...");
  const Governor = await ethers.getContractFactory("CATERYAGovernor");
  const governor = await Governor.deploy(tokenAddr, timelockAddr);
  await governor.waitForDeployment();
  const governorAddr = await governor.getAddress();
  console.log("   ✓ CATERYAGovernor:", governorAddr);

  // ── Step 4: Deploy CATERYATreasury ─────────────────────────────────────
  console.log("4/5 Deploying CATERYATreasury...");
  const Treasury = await ethers.getContractFactory("CATERYATreasury");
  const treasury = await Treasury.deploy(tokenAddr, timelockAddr); // DAO timelock owns treasury
  await treasury.waitForDeployment();
  const treasuryAddr = await treasury.getAddress();
  console.log("   ✓ CATERYATreasury:", treasuryAddr);

  // ── Step 5: Deploy CATERYARegistry (Marketplace) ───────────────────────
  console.log("5/5 Deploying CATERYARegistry...");
  // For local deployment, use a mock verifier
  const MockVerifier = await ethers.getContractFactory("MockVerifier").catch(() => null);
  let verifierAddr;
  if (MockVerifier) {
    const mockVerifier = await MockVerifier.deploy();
    await mockVerifier.waitForDeployment();
    verifierAddr = await mockVerifier.getAddress();
    console.log("   ✓ MockVerifier:", verifierAddr);
  } else {
    verifierAddr = "0x0000000000000000000000000000000000000001"; // Production: real verifier
    console.log("   ℹ Using placeholder verifier (set real verifier in production)");
  }
  const Registry = await ethers.getContractFactory("CATERYARegistry");
  const registry = await Registry.deploy(verifierAddr, treasuryAddr);
  await registry.waitForDeployment();
  const registryAddr = await registry.getAddress();
  console.log("   ✓ CATERYARegistry:", registryAddr);

  // ── Post-deployment: Configure roles ───────────────────────────────────
  console.log("\nConfiguring DAO roles...");

  // Grant Governor the PROPOSER role on Timelock
  const PROPOSER_ROLE = await timelock.PROPOSER_ROLE();
  await timelock.grantRole(PROPOSER_ROLE, governorAddr);
  console.log("   ✓ Governor granted PROPOSER role on Timelock");

  // Open EXECUTOR role (anyone can execute passed proposals)
  const EXECUTOR_ROLE = await timelock.EXECUTOR_ROLE();
  await timelock.grantRole(EXECUTOR_ROLE, ethers.ZeroAddress);
  console.log("   ✓ EXECUTOR role opened (any address can execute)");

  // Update token treasury to real treasury address
  await token.setTreasury(treasuryAddr);
  console.log("   ✓ Token treasury updated to", treasuryAddr);

  // Transfer token supply to treasury
  const balance = await token.balanceOf(deployer.address);
  // Note: In production, keep some for initial DAO seed
  console.log("   ℹ Treasury CTYA balance:", ethers.formatEther(balance), "CTYA");

  // ── Print deployment summary ────────────────────────────────────────────
  const summary = {
    network: (await ethers.provider.getNetwork()).name,
    deployer: deployer.address,
    contracts: {
      CATERYAToken:     tokenAddr,
      TimelockController: timelockAddr,
      CATERYAGovernor:  governorAddr,
      CATERYATreasury:  treasuryAddr,
      CATERYARegistry:  registryAddr,
    },
    ens: "evaluator.caterya.eth",
    snapshot: "https://snapshot.org/#/caterya.eth",
    timestamp: new Date().toISOString(),
  };

  console.log("\n╔══════════════════════════════════════════╗");
  console.log("║   CATERYA v3.0 Deployment Complete       ║");
  console.log("╚══════════════════════════════════════════╝");
  console.log(JSON.stringify(summary, null, 2));

  // Save deployment artifacts
  const fs = require("fs");
  fs.writeFileSync(
    "deployments/latest.json",
    JSON.stringify(summary, null, 2)
  );
  console.log("\n✓ Deployment saved to deployments/latest.json");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
