import React from "react";
import { Navbar } from "@/components/Navbar";

export default function ContactPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 py-14 sm:px-6">
        <div className="rounded-xl border border-slate-200 bg-white p-8">
          <h1 className="text-2xl font-bold text-slate-900">Contact & Institutional Onboarding</h1>
          <p className="mt-2 text-sm text-slate-600">
            For institutional KYB verification, Sepolia/Mainnet deployment support, or security disclosures,
            register an organization account or open a support ticket in your portal.
          </p>
          <div className="mt-6 rounded-lg bg-slate-50 border border-slate-200 p-4 text-sm text-slate-700 space-y-1">
            <div><span className="font-medium">API Documentation:</span> /docs (FastAPI OpenAPI)</div>
            <div><span className="font-medium">Security Policy:</span> SECURITY.md in repository root</div>
          </div>
        </div>
      </main>
    </div>
  );
}
