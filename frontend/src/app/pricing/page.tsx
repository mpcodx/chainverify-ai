import React from "react";
import Link from "next/link";
import { Navbar } from "@/components/Navbar";

export default function PricingPage() {
  const tiers = [
    {
      name: "Institution Starter",
      price: "Self-Hosted / OSS",
      features: ["Up to 5 staff members", "Local Anvil or Sepolia testnet", "QR PNG/SVG generation", "Public verification portal"],
    },
    {
      name: "Enterprise Issuer",
      price: "Custom SLA",
      features: ["Unlimited issuances & bulk upload", "AWS KMS managed transaction signing", "ClamAV malware scanning & S3 SSE-KMS", "API keys & webhook event sync"],
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="mx-auto max-w-5xl px-4 py-14 sm:px-6">
        <h1 className="text-3xl font-bold text-slate-900">Deployment & Licensing</h1>
        <p className="mt-2 text-slate-600">Run ChainVerify AI on your own infrastructure or deploy managed enterprise clusters.</p>
        <div className="mt-8 grid gap-6 md:grid-cols-2">
          {tiers.map((tier) => (
            <div key={tier.name} className="rounded-xl border border-slate-200 bg-white p-6 flex flex-col justify-between">
              <div>
                <h2 className="text-xl font-semibold text-slate-900">{tier.name}</h2>
                <div className="mt-2 text-2xl font-bold text-navy-900">{tier.price}</div>
                <ul className="mt-4 space-y-2 text-sm text-slate-600">
                  {tier.features.map((f) => (
                    <li key={f}>• {f}</li>
                  ))}
                </ul>
              </div>
              <Link href="/register" className="mt-6 inline-block rounded-lg bg-navy-900 px-4 py-2.5 text-center text-sm font-medium text-white">
                Get Started
              </Link>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
