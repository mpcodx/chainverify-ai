import React from "react";
import { Navbar } from "@/components/Navbar";
import { VerificationChecker } from "@/components/VerificationChecker";

export default async function VerifyDocumentPage({
  params,
}: {
  params: Promise<{ documentId: string }>;
}) {
  const { documentId } = await params;

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-slate-900">Credential Verification</h1>
          <p className="mt-2 text-sm text-slate-600">
            Checking cryptographic commitment and revocation status for{" "}
            <span className="font-mono font-semibold text-slate-900">{documentId}</span>.
          </p>
        </div>
        <VerificationChecker initialDocId={documentId} />
      </main>
    </div>
  );
}
