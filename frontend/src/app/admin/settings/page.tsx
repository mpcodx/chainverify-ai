"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export default function AdminSettingsPage() {
  const bcStatus = useQuery({ queryKey: ["bc-status"], queryFn: () => api.getBlockchainStatus() });

  return (
    <div className="max-w-2xl rounded-xl border border-slate-200 bg-white p-6 space-y-4">
      <h2 className="text-lg font-semibold text-slate-900">Platform Security & Blockchain Settings</h2>
      <p className="text-sm text-slate-600">
        Runtime configuration is controlled via environment variables and secrets manager bindings.
      </p>
      <pre className="rounded-lg bg-slate-50 p-4 text-xs text-slate-700 overflow-auto">
        {JSON.stringify(bcStatus.data ?? {}, null, 2)}
      </pre>
    </div>
  );
}
