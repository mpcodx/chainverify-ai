"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export default function AdminDashboardPage() {
  const overview = useQuery({
    queryKey: ["admin-overview"],
    queryFn: () => api.getOverviewAnalytics(),
  });

  if (overview.isLoading) {
    return (
      <div className="grid gap-4 sm:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-24 animate-pulse rounded-xl bg-slate-200" />
        ))}
      </div>
    );
  }

  const d = overview.data;
  const cards = [
    ["Total Organizations", d?.total_organizations ?? 0],
    ["Active Organizations", d?.active_organizations ?? 0],
    ["Total Users", d?.total_users ?? 0],
    ["Total Documents", d?.total_documents ?? 0],
    ["Blockchain Txs", d?.total_transactions ?? 0],
    ["Verification Success", `${d?.verification_success_rate ?? 0}%`],
    ["Security Alerts", d?.security_alerts ?? 0],
    ["RPC Connected", d?.network_status?.connected ? "Online" : "Offline"],
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map(([label, val]) => (
          <div key={String(label)} className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="text-xs font-medium text-slate-500">{label}</div>
            <div className="mt-2 text-2xl font-bold text-slate-900">{String(val)}</div>
          </div>
        ))}
      </div>
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">EVM Network Status</h2>
        <pre className="mt-3 rounded-lg bg-slate-50 p-3 text-xs text-slate-700 overflow-auto">
          {JSON.stringify(d?.network_status ?? {}, null, 2)}
        </pre>
      </div>
    </div>
  );
}
