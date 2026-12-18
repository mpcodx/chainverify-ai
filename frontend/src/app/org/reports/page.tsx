"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { api } from "@/services/api";

export default function OrgReportsPage() {
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api.listOrganizations() });
  const orgId = orgs.data?.items[0]?.id;
  const overview = useQuery({
    queryKey: ["org-overview", orgId],
    queryFn: () => api.getOverviewAnalytics(orgId!),
    enabled: Boolean(orgId),
  });
  const docs = useQuery({
    queryKey: ["org-report-docs", orgId],
    queryFn: () => api.listDocuments({ organization_id: orgId }),
    enabled: Boolean(orgId),
  });

  const exportCsv = () => {
    const rows = docs.data?.items || [];
    const header = "public_document_id,title,document_type,status,sha256_digest,commitment_hex,tx_hash\n";
    const body = rows
      .map(
        (d) =>
          `"${d.public_document_id}","${d.title.replace(/"/g, '""')}","${d.document_type}","${d.status}","${d.sha256_digest || ""}","${d.commitment_hex || ""}","${d.tx_hash || ""}"`
      )
      .join("\n");
    const blob = new Blob([header + body], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "chainverify-organization-report.csv";
    a.click();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Compliance & Issuance Reports</h2>
          <p className="text-sm text-slate-600">Export cryptographic issuance records backed by live database state.</p>
        </div>
        <button
          type="button"
          onClick={exportCsv}
          className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white"
        >
          <Download className="h-4 w-4" />
          Export CSV
        </button>
      </div>
      <pre className="rounded-xl border border-slate-200 bg-white p-5 text-xs text-slate-700 overflow-auto">
        {JSON.stringify(overview.data ?? {}, null, 2)}
      </pre>
    </div>
  );
}
