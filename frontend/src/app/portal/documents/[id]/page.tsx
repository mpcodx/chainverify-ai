"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy } from "lucide-react";
import { api, ApiError } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

export default function UserDocumentDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const { notify } = useToast();
  const qc = useQueryClient();
  const [qrUrl, setQrUrl] = useState<string | null>(null);

  const docQuery = useQuery({ queryKey: ["doc", id], queryFn: () => api.getDocument(id) });

  useEffect(() => {
    api.getQrBlobUrl(id, "png").then(setQrUrl).catch(() => {});
  }, [id]);

  const doc = docQuery.data;
  if (!doc) return <div className="h-32 animate-pulse rounded-xl bg-slate-200" />;

  const toggleSharing = async () => {
    try {
      await api.updateSharing(id, {
        sharing_enabled: !doc.sharing_enabled,
        allow_public_download: doc.allow_public_download,
        allow_owner_download: doc.allow_owner_download,
      });
      notify("Sharing preference updated", "success");
      await qc.invalidateQueries({ queryKey: ["doc", id] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to update", "error");
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="rounded-xl border border-slate-200 bg-white p-6 lg:col-span-2 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold text-slate-900">{doc.title}</h2>
          <StatusBadge status={doc.status} />
        </div>
        <div className="text-xs font-mono text-slate-500">{doc.public_document_id}</div>
        <div className="rounded-lg bg-slate-50 p-3 flex items-center justify-between gap-2 text-xs">
          <span className="truncate text-blue-700">{doc.verification_url}</span>
          <button
            type="button"
            onClick={() => {
              if (doc.verification_url) {
                void navigator.clipboard.writeText(doc.verification_url);
                notify("Verification link copied", "success");
              }
            }}
            className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 text-slate-700"
          >
            <Copy className="h-3 w-3" /> Copy
          </button>
        </div>
        <button
          type="button"
          onClick={() => void toggleSharing()}
          className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
        >
          {doc.sharing_enabled ? "Disable Public Sharing" : "Enable Public Sharing"}
        </button>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 flex flex-col items-center">
        <h3 className="text-sm font-semibold text-slate-900">QR Credential</h3>
        {qrUrl && <img src={qrUrl} alt="Credential QR" className="mt-4 h-44 w-44 rounded border p-2" />}
      </div>
    </div>
  );
}
