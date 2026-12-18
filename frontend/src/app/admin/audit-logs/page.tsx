"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/components/ToastProvider";

export default function AdminAuditLogsPage() {
  const { notify } = useToast();
  const logs = useQuery({ queryKey: ["audit-logs"], queryFn: () => api.listAuditLogs() });
  const [chainInfo, setChainInfo] = useState<{ chain_valid: boolean; entries_checked: number } | null>(null);

  const verifyChain = async () => {
    const res = await api.verifyAuditChain();
    setChainInfo(res);
    notify(
      res.chain_valid
        ? `Audit chain verified (${res.entries_checked} entries)`
        : "Audit chain tamper detected!",
      res.chain_valid ? "success" : "error"
    );
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Tamper-Evident Audit Chain</h2>
          {chainInfo && (
            <p className="text-xs text-slate-600 mt-1">
              Integrity: {chainInfo.chain_valid ? "VALID" : "TAMPERED"} ({chainInfo.entries_checked} entries checked)
            </p>
          )}
        </div>
        <button
          type="button"
          onClick={() => void verifyChain()}
          className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white"
        >
          <ShieldCheck className="h-4 w-4" />
          Verify Hash Chain
        </button>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">#</th><th className="px-4 py-3">Action</th><th className="px-4 py-3">Resource</th><th className="px-4 py-3">Severity</th><th className="px-4 py-3">Entry Hash</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {logs.data?.items.map((log) => (
              <tr key={String(log.id)}>
                <td className="px-4 py-3 font-mono text-xs">{String(log.sequence_number)}</td>
                <td className="px-4 py-3 font-medium">{String(log.action)}</td>
                <td className="px-4 py-3 text-xs">{String(log.resource_type)} / {String(log.resource_id || "—")}</td>
                <td className="px-4 py-3">{String(log.severity)}</td>
                <td className="px-4 py-3 font-mono text-xs">{String(log.entry_hash).slice(0, 16)}...</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
