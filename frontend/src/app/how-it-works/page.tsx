import React from "react";
import { Navbar } from "@/components/Navbar";

export default function HowItWorksPage() {
  const steps = [
    ["1. Institutional KYB Onboarding", "Organizations register and upload verification documents. Platform Super Admins review and approve institutions independently of wallet ownership."],
    ["2. Secure Upload & Fingerprinting", "Issuers upload PDF or image certificates. The backend validates magic bytes, encrypts the file in private storage, and calculates SHA-256."],
    ["3. Salted Commitment & Anchoring", "A random 32-byte salt produces SHA-256('CHAINVERIFY_V1:' || digest || salt). Only the commitment and opaque document key are submitted to DocumentRegistry.sol."],
    ["4. QR Generation & Sharing", "Each issued credential receives an opaque identifier (e.g., CV-2026-A1B2C3D4) and downloadable PNG/SVG QR codes."],
    ["5. Independent Public Verification", "Verifiers scan the QR or upload the file. The backend checks on-chain existence, commitment equality, confirmations, and revocation status."],
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 py-14 sm:px-6">
        <h1 className="text-3xl font-bold text-slate-900">How ChainVerify AI Works</h1>
        <div className="mt-8 space-y-4">
          {steps.map(([title, desc]) => (
            <div key={title} className="rounded-xl border border-slate-200 bg-white p-6">
              <h2 className="text-base font-semibold text-slate-900">{title}</h2>
              <p className="mt-1.5 text-sm text-slate-600">{desc}</p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
