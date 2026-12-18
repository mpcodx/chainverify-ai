import React from "react";
import { Navbar } from "@/components/Navbar";

export default function FeaturesPage() {
  const features = [
    ["Cryptographic Commitments", "SHA-256 file digests combined with AES-256-GCM encrypted 32-byte salts prevent rainbow-table correlation on public ledgers."],
    ["Hardened Upload Pipeline", "Magic-byte inspection, path sanitization, size caps, and optional ClamAV streaming scans validate PDF, PNG, JPG, and WebP files."],
    ["Idempotent Web3 Pipeline", "Nonce-aware EVM transaction construction, gas estimation, confirmation tracking, and contract event synchronization."],
    ["RBAC & Multi-Tenancy", "Strict backend organization isolation across Super Admin, Organization Admin, Organization Staff, Document Owner, and Public Visitor roles."],
    ["QR Code Issuance", "Generate PNG and SVG QR codes encoding opaque verification URLs with policy-driven access revocation."],
    ["Local AI OCR & Heuristics", "PyMuPDF and optional Tesseract extract text, classify credential types, flag duplicates, and compute advisory tampering risk."],
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="mx-auto max-w-5xl px-4 py-14 sm:px-6">
        <h1 className="text-3xl font-bold text-slate-900">Platform Capabilities</h1>
        <p className="mt-2 text-slate-600">
          Security-first credential issuance, blockchain anchoring, and independent public verification.
        </p>
        <div className="mt-8 grid gap-5 sm:grid-cols-2">
          {features.map(([title, desc]) => (
            <div key={title} className="rounded-xl border border-slate-200 bg-white p-6">
              <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
