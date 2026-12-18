import React from "react";
import { Navbar } from "@/components/Navbar";
import { VerificationChecker } from "@/components/VerificationChecker";

export default function VerifyIndexPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-slate-900">Public Document Verification</h1>
          <p className="mt-2 text-sm text-slate-600">
            Verify credential authenticity directly against Ethereum smart contract commitments. No account required.
          </p>
        </div>
        <VerificationChecker />
      </main>
    </div>
  );
}
