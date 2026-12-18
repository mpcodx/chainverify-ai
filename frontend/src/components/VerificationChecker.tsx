"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, FileUp, Search, ShieldAlert, XCircle } from "lucide-react";
import { api, ApiError } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";
import type { VerificationResult } from "@/types/api";

export function VerificationChecker({ initialDocId = "" }: { initialDocId?: string }) {
  const [documentId, setDocumentId] = useState(initialDocId);
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<VerificationResult | null>(null);

  const runVerification = async (targetId: string, selectedFile: File | null) => {
    const cleaned = targetId.trim().toUpperCase();
    if (!cleaned) return;
    setLoading(true);
    setError(null);
    try {
      const res = selectedFile
        ? await api.verifyWithUpload(cleaned, selectedFile)
        : await api.verifyById(cleaned);
      setResult(res);
    } catch (err) {
      setResult(null);
      setError(err instanceof ApiError ? err.message : "Verification request failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialDocId) {
      void runVerification(initialDocId, null);
    }
  }, [initialDocId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await runVerification(documentId, file);
  };

  return (
    <div className="space-y-6">
      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4"
      >
        <div>
          <label className="block text-sm font-medium text-slate-700">
            Document Verification ID
          </label>
          <div className="mt-1.5 flex gap-3">
            <input
              type="text"
              value={documentId}
              onChange={(e) => setDocumentId(e.target.value)}
              placeholder="e.g. CV-2026-A1B2C3D4"
              className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm font-mono uppercase focus:border-blue-600 focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || !documentId.trim()}
              className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
            >
              <Search className="h-4 w-4" />
              {loading ? "Verifying..." : "Verify"}
            </button>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">
            Optional: Upload Original File for Cryptographic SHA-256 Comparison
          </label>
          <label className="mt-1.5 flex cursor-pointer items-center gap-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-600 hover:border-blue-400">
            <FileUp className="h-4 w-4 text-slate-500" />
            <span>{file ? `${file.name} (${Math.round(file.size / 1024)} KB)` : "Select PDF, PNG, JPG, or WebP document..."}</span>
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>
        </div>
      </form>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      )}

      {result && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-3">
              {result.status === "VERIFIED" ? (
                <CheckCircle2 className="h-7 w-7 text-emerald-600" />
              ) : result.status === "REVOKED" || result.status === "MODIFIED" || result.status === "INVALID" ? (
                <XCircle className="h-7 w-7 text-rose-600" />
              ) : (
                <ShieldAlert className="h-7 w-7 text-amber-600" />
              )}
              <div>
                <div className="text-lg font-semibold text-slate-900">
                  {result.document_title || result.public_document_id}
                </div>
                <div className="text-xs font-mono text-slate-500">{result.public_document_id}</div>
              </div>
            </div>
            <StatusBadge status={result.status} />
          </div>

          <p className="text-sm text-slate-700">{result.message}</p>

          <dl className="grid gap-4 sm:grid-cols-2 text-sm">
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Issuing Organization</dt>
              <dd className="mt-1 font-medium text-slate-900">
                {result.issuer_name || "Unknown"}{" "}
                {result.issuer_verified && (
                  <span className="ml-1 text-xs text-emerald-700">(KYB Verified)</span>
                )}
              </dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Blockchain Check</dt>
              <dd className="mt-1 font-medium text-slate-900">
                {result.blockchain_checked
                  ? `Verified (${result.confirmations} confirmations)`
                  : "Not confirmed on RPC"}
              </dd>
            </div>
            {result.commitment_hex && (
              <div className="rounded-lg bg-slate-50 p-3 sm:col-span-2">
                <dt className="text-xs text-slate-500">On-Chain Salted Commitment (bytes32)</dt>
                <dd className="mt-1 font-mono text-xs text-slate-800 break-all">
                  {result.commitment_hex}
                </dd>
              </div>
            )}
            {result.tx_hash && (
              <div className="rounded-lg bg-slate-50 p-3 sm:col-span-2">
                <dt className="text-xs text-slate-500">Transaction Reference</dt>
                <dd className="mt-1 font-mono text-xs text-slate-800 break-all">
                  {result.tx_hash}
                </dd>
              </div>
            )}
            {result.revocation_reason && (
              <div className="rounded-lg bg-rose-50 border border-rose-200 p-3 sm:col-span-2">
                <dt className="text-xs font-medium text-rose-700">Revocation Reason</dt>
                <dd className="mt-1 text-sm text-rose-900">{result.revocation_reason}</dd>
              </div>
            )}
          </dl>
        </div>
      )}
    </div>
  );
}
