"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export default function UserHistoryPage() {
  const docs = useQuery({ queryKey: ["my-docs"], queryFn: () => api.listDocuments() });
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-4">
      <h2 className="text-lg font-semibold text-slate-900">Credential Verification Timeline</h2>
      <p className="text-sm text-slate-600">
        Select a document from My Documents to inspect individual blockchain confirmations and verification events.
      </p>
      <div className="text-sm text-slate-700">
        Tracked credentials: <strong>{docs.data?.total ?? 0}</strong>
      </div>
    </div>
  );
}
