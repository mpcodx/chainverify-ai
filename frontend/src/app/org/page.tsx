"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, ApiError } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

export default function OrgDashboardPage() {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [orgName, setOrgName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [creating, setCreating] = useState(false);

  const orgsQuery = useQuery({
    queryKey: ["orgs"],
    queryFn: () => api.listOrganizations(),
  });

  const activeOrg = orgsQuery.data?.items[0];

  const overviewQuery = useQuery({
    queryKey: ["org-overview", activeOrg?.id],
    queryFn: () => api.getOverviewAnalytics(activeOrg!.id),
    enabled: Boolean(activeOrg?.id),
  });

  const docAnalyticsQuery = useQuery({
    queryKey: ["org-doc-analytics", activeOrg?.id],
    queryFn: () => api.getDocumentAnalytics(activeOrg!.id),
    enabled: Boolean(activeOrg?.id),
  });

  const recentDocsQuery = useQuery({
    queryKey: ["org-recent-docs", activeOrg?.id],
    queryFn: () => api.listDocuments({ organization_id: activeOrg!.id, page: 1 }),
    enabled: Boolean(activeOrg?.id),
  });

  const handleCreateOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      await api.createOrganization({
        name: orgName,
        organization_type: "educational_institution",
        country: "US",
        contact_email: contactEmail,
      });
      notify("Organization registered and queued for KYB verification", "success");
      await qc.invalidateQueries({ queryKey: ["orgs"] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to create organization", "error");
    } finally {
      setCreating(false);
    }
  };

  if (orgsQuery.isLoading) {
    return (
      <div className="grid gap-4 sm:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-24 animate-pulse rounded-xl bg-slate-200" />
        ))}
      </div>
    );
  }

  if (!activeOrg) {
    return (
      <div className="mx-auto max-w-lg rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-lg font-semibold text-slate-900">Register Your Organization</h2>
        <p className="mt-1 text-sm text-slate-600">
          Create an organization profile to submit KYB documents and issue blockchain credentials.
        </p>
        <form onSubmit={handleCreateOrg} className="mt-5 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">Organization Name</label>
            <input
              required
              value={orgName}
              onChange={(e) => setOrgName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Apex University"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Official Contact Email</label>
            <input
              required
              type="email"
              value={contactEmail}
              onChange={(e) => setContactEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="registrar@apex.edu"
            />
          </div>
          <button
            type="submit"
            disabled={creating}
            className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white"
          >
            {creating ? "Creating..." : "Create Organization"}
          </button>
        </form>
      </div>
    );
  }

  const stats = overviewQuery.data;
  const metrics = [
    ["Total Documents", stats?.total_documents ?? 0],
    ["Issued On-Chain", stats?.issued_documents ?? 0],
    ["Revoked", stats?.revoked_documents ?? 0],
    ["Pending Txs", stats?.pending_transactions ?? 0],
    ["Failed Txs", stats?.failed_transactions ?? 0],
    ["Verification Requests", stats?.total_verifications ?? 0],
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{activeOrg.name}</h2>
          <p className="text-xs text-slate-500">
            {activeOrg.contact_email} • KYB Status:{" "}
            <StatusBadge status={activeOrg.verification_status} />
          </p>
        </div>
        <Link
          href="/org/issue"
          className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white hover:bg-navy-800"
        >
          Issue New Document
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
        {metrics.map(([label, value]) => (
          <div key={String(label)} className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="text-xs font-medium text-slate-500">{label}</div>
            <div className="mt-2 text-2xl font-bold text-slate-900">{value}</div>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="text-sm font-semibold text-slate-900">Monthly Document Activity</h3>
          <div className="mt-4 h-64">
            {docAnalyticsQuery.data?.monthly_issuance.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={docAnalyticsQuery.data.monthly_issuance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" fontSize={12} />
                  <YAxis allowDecimals={false} fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0f172a" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-slate-500">
                No document activity recorded yet.
              </div>
            )}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="text-sm font-semibold text-slate-900">Recent Documents</h3>
          <div className="mt-4 space-y-3">
            {recentDocsQuery.data?.items.length ? (
              recentDocsQuery.data.items.slice(0, 5).map((doc) => (
                <Link
                  key={doc.id}
                  href={`/org/documents/${doc.id}`}
                  className="flex items-center justify-between rounded-lg border border-slate-100 p-3 hover:bg-slate-50"
                >
                  <div>
                    <div className="text-sm font-medium text-slate-900">{doc.title}</div>
                    <div className="text-xs font-mono text-slate-500">{doc.public_document_id}</div>
                  </div>
                  <StatusBadge status={doc.status} />
                </Link>
              ))
            ) : (
              <div className="py-10 text-center text-sm text-slate-500">
                No documents uploaded yet.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
