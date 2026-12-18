import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Building2,
  Cpu,
  FileCheck2,
  Lock,
  QrCode,
  ShieldCheck,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";

export default function HomePage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <Navbar />

      <section className="bg-navy-900 text-white">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-slate-700 bg-navy-800 px-3 py-1 text-xs font-medium text-blue-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              Ethereum Sepolia & Local EVM Compatible
            </div>
            <h1 className="mt-6 text-4xl font-bold tracking-tight sm:text-5xl">
              Trust Every Document. Verify on Blockchain.
            </h1>
            <p className="mt-5 text-lg text-slate-300 leading-relaxed">
              ChainVerify AI empowers universities, enterprises, and public institutions to issue
              tamper-evident digital credentials anchored with salted SHA-256 commitments on
              Ethereum—without ever exposing personal data or files on-chain.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                href="/verify"
                className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white hover:bg-blue-500"
              >
                Verify a Document
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/register"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-600 bg-navy-800 px-5 py-3 text-sm font-semibold text-white hover:bg-navy-700"
              >
                Register Institution
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold text-slate-900">
            Enterprise-Grade Verification Architecture
          </h2>
          <p className="mt-2 text-slate-600">
            Built with strict separation of off-chain encrypted storage, cryptographic
            commitments, and verifiable smart contract state.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {[
            {
              icon: <Lock className="h-5 w-5 text-blue-600" />,
              title: "Salted SHA-256 Commitments",
              desc: "Every issued document generates a 32-byte CSPRNG salt encrypted with AES-256-GCM. Only the opaque commitment is anchored on-chain.",
            },
            {
              icon: <FileCheck2 className="h-5 w-5 text-blue-600" />,
              title: "Solidity DocumentRegistry",
              desc: "OpenZeppelin AccessControl, Pausable, and ReentrancyGuard protect issuer authorization, immutable registration, and event-logged revocation.",
            },
            {
              icon: <QrCode className="h-5 w-5 text-blue-600" />,
              title: "Instant QR & File Verification",
              desc: "Public verifiers check document IDs, scan QR codes, or upload original PDFs/images for constant-time commitment comparison.",
            },
            {
              icon: <Building2 className="h-5 w-5 text-blue-600" />,
              title: "KYB Organization Governance",
              desc: "Wallet ownership alone never grants issuer trust. Super Admin KYB review is decoupled from on-chain issuer authorization.",
            },
            {
              icon: <Cpu className="h-5 w-5 text-blue-600" />,
              title: "Advisory AI Intelligence",
              desc: "Local OCR, document classification, duplicate detection, and metadata anomaly heuristics assist reviewers without overriding cryptography.",
            },
            {
              icon: <ShieldCheck className="h-5 w-5 text-blue-600" />,
              title: "Tamper-Evident Audit Chain",
              desc: "Every security and issuance event is hash-chained sequentially so retrospective log modifications are immediately detectable.",
            },
          ].map((card) => (
            <div
              key={card.title}
              className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50">
                {card.icon}
              </div>
              <h3 className="mt-4 text-base font-semibold text-slate-900">{card.title}</h3>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">{card.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-slate-50 py-8">
        <div className="mx-auto flex max-w-7xl flex-col sm:flex-row items-center justify-between gap-4 px-4 text-sm text-slate-500 sm:px-6 lg:px-8">
          <span>ChainVerify AI — Blockchain Digital Identity & Document Verification</span>
          <div className="flex gap-5">
            <Link href="/features" className="hover:text-slate-900">Features</Link>
            <Link href="/how-it-works" className="hover:text-slate-900">How It Works</Link>
            <Link href="/verify" className="hover:text-slate-900">Verify</Link>
            <Link href="/contact" className="hover:text-slate-900">Contact</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
