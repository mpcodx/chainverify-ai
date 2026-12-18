"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

export default function AdminBlockchainPage() {
  const { notify } = useToast();
  const qc = useQueryClient();
  const statusQuery = useQuery({ queryKey: ["bc-status"], queryFn: () => api.getBlockchainStatus() });
  const txsQuery = useQuery({ queryKey: ["bc-txs"], queryFn: () => api.listTransactions() });

  const syncEvents = async () => {
    try {
      const res = await api.syncBlockchainEvents();
      notify(`Synced ${res.synced_events} new contract events`, "success");
      await qc.invalidateQueries({ queryKey: ["bc-txs"] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Sync failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h2 className="text-base font-semibold text-slate-900">EVM Network & Event Listener</h2>
          <p className="text-xs text-slate-500">
            Network: {String(statusQuery.data?.network_name || "—")} • Connected:{" "}
            {statusQuery.data?.connected ? "Yes" : "No"}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void syncEvents()}
          className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white"
        >
          Sync Contract Events
        </button>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Operation</th><th className="px-4 py-3">Tx Hash</th><th className="px-4 py-3">Block</th><th className="px-4 py-3">Status</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {txsQuery.data?.items.map((tx) => (
              <tr key={String(tx.id)}>
                <td className="px-4 py-3">{String(tx.operation_type)}</td>
                <td className="px-4 py-3 font-mono text-xs">{String(tx.tx_hash || "—")}</td>
                <td className="px-4 py-3">{String(tx.block_number ?? "—")}</td>
                <td className="px-4 py-3"><StatusBadge status={String(tx.status)} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
