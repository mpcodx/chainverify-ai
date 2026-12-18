"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Cpu, Download, QrCode, ShieldAlert } from "lucide-react";
import { api, ApiError } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

export default function OrgDocumentDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const { notify } = useToast();
  const qc = useQueryClient();
  const [qrUrl, setQrUrl] = useState<string | null>(null);
  const [revokeReason, setRevokeReason] = useState("");
  const [showRevokeModal, setShowRevokeModal] = useState(false);

  const docQuery = useQuery({
    queryKey: ["doc", id],
    queryFn: () => api.getDocument(id),
  });

  const historyQuery = useQuery({
    queryKey: ["doc-history", id],
    queryFn: () => api.getDocumentHistory(id),
  });

  const aiQuery = useQuery({
    queryKey: ["doc-ai", id],
    queryFn: () => api.getDocumentAnalysis(id),
    retry: false,
  });

  useEffect(() => {
    let active = true;
    api
      .getQrBlobUrl(id, "png")
      .then((url) => {
        if (active) setQrUrl(url);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [id]);

  const handleIssue = async () => {
    try {
      await api.issueDocument({ document_id: id });
      notify("Document commitment generated and submitted", "success");
      await qc.invalidateQueries({ queryKey: ["doc", id] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Issue failed", "error");
    }
  };

  const handleAnalyze = async () => {
    try {
      await api.analyzeDocument(id);
      notify("AI advisory analysis completed", "success");
      await qc.invalidateQueries({ queryKey: ["doc-ai", id] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "AI analysis failed", "error");
    }
  };

  const handleRevoke = async () => {
    try {
      await api.revokeDocument(id, revokeReason);
      notify("Document revoked", "success");
      setShowRevokeModal(false);
      await qc.invalidateQueries({ queryKey: ["doc", id] });
      await qc.invalidateQueries({ queryKey: ["doc-history", id] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Revocation failed", "error");
    }
  };

  const downloadQr = async (fmt: "png" | "svg") => {
    const url = await api.getQrBlobUrl(id, fmt);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${docQuery.data?.public_document_id || "qr"}.${fmt}`;
    a.click();
  };

  const doc = docQuery.data;
  if (!doc) {
    return <div className="h-40 animate-pulse rounded-xl bg-slate-200" />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-6">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-slate-900">{doc.title}</h2>
            <StatusBadge status={doc.status} />
          </div>
          <p className="mt-1 font-mono text-xs text-slate-500">{doc.public_document_id}</p>
        </div>

        <div className="flex flex-wrap gap-2">
          {doc.status === "uploaded" && (
            <button
              type="button"
              onClick={() => void handleIssue()}
              className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white"
            >
              Issue Commitment
            </button>
          )}
          <button
            type="button"
            onClick={() => void handleAnalyze()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Cpu className="h-4 w-4" />
            Run AI Analysis
          </button>
          {doc.status !== "revoked" && (
            <button
              type="button"
              onClick={() => setShowRevokeModal(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-rose-300 bg-rose-50 px-3.5 py-2 text-sm font-medium text-rose-700 hover:bg-rose-100"
            >
              <ShieldAlert className="h-4 w-4" />
              Revoke
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2 space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">Cryptographic & Blockchain Record</h3>
          <dl className="grid gap-3 text-sm">
            <div>
              <dt className="text-xs text-slate-500">SHA-256 Digest</dt>
              <dd className="font-mono text-xs break-all text-slate-800">{doc.sha256_digest || "—"}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Salted Commitment (bytes32)</dt>
              <dd className="font-mono text-xs break-all text-slate-800">{doc.commitment_hex || "Not yet issued"}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Blockchain Transaction</dt>
              <dd className="font-mono text-xs break-all text-slate-800">{doc.tx_hash || "—"}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Public Verification Link</dt>
              <dd className="text-xs text-blue-600 break-all">{doc.verification_url}</dd>
            </div>
          </dl>

          {aiQuery.data && (
            <div className="mt-4 rounded-lg border border-blue-200 bg-blue-50/50 p-4 space-y-2">
              <div className="text-xs font-semibold uppercase text-blue-800">
                Advisory AI Intelligence ({aiQuery.data.ocr_engine})
              </div>
              <p className="text-sm text-slate-800">{aiQuery.data.advisory_summary}</p>
              <div className="text-xs text-slate-600">
                Category: <strong>{aiQuery.data.predicted_category}</strong> ({Math.round(aiQuery.data.category_confidence * 100)}%) •
                Duplicate detected: <strong>{aiQuery.data.duplicate_detected ? "Yes" : "No"}</strong> •
                Tampering risk score: <strong>{aiQuery.data.tampering_risk_score}</strong>
              </div>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 flex flex-col items-center text-center">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <QrCode className="h-4 w-4" />
            Verification QR Code
          </div>
          {qrUrl ? (
            <img src={qrUrl} alt="Verification QR" className="mt-4 h-44 w-44 rounded border border-slate-200 p-2" />
          ) : (
            <div className="mt-4 h-44 w-44 animate-pulse rounded bg-slate-100" />
          )}
          <div className="mt-4 flex gap-2">
            <button
              type="button"
              onClick={() => void downloadQr("png")}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
            >
              <Download className="h-3.5 w-3.5" /> PNG
            </button>
            <button
              type="button"
              onClick={() => void downloadQr("svg")}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
            >
              <Download className="h-3.5 w-3.5" /> SVG
            </button>
          </div>
        </div>
      </div>

      {historyQuery.data && (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="text-sm font-semibold text-slate-900">Document Audit & Transaction History</h3>
          <pre className="mt-3 max-h-60 overflow-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
            {JSON.stringify(historyQuery.data, null, 2)}
          </pre>
        </div>
      )}

      {showRevokeModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
            <h3 className="text-lg font-semibold text-slate-900">Revoke Document</h3>
            <p className="mt-1 text-sm text-slate-600">
              Revocation records a permanent revocation event without deleting original issuance history.
            </p>
            <textarea
              rows={3}
              value={revokeReason}
              onChange={(e) => setRevokeReason(e.target.value)}
              placeholder="Provide official revocation reason..."
              className="mt-4 w-full rounded-lg border border-slate-300 p-3 text-sm"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowRevokeModal(false)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={revokeReason.trim().length < 5}
                onClick={() => void handleRevoke()}
                className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
              >
                Confirm Revocation
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
