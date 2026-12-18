"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function OrgSettingsPage() {
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api.listOrganizations() });
  const org = orgs.data?.items[0];

  if (!org) return <div className="text-sm text-slate-600">No organization found.</div>;

  return (
    <div className="max-w-2xl rounded-xl border border-slate-200 bg-white p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900">{org.name}</h2>
        <StatusBadge status={org.verification_status} />
      </div>
      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        <div><dt className="text-xs text-slate-500">Organization Type</dt><dd>{org.organization_type}</dd></div>
        <div><dt className="text-xs text-slate-500">Contact Email</dt><dd>{org.contact_email}</dd></div>
        <div className="sm:col-span-2">
          <dt className="text-xs text-slate-500">Issuer Wallet Address</dt>
          <dd className="font-mono text-xs">{org.issuer_wallet_address || "Not configured"}</dd>
        </div>
        <div><dt className="text-xs text-slate-500">Blockchain Authorized</dt><dd>{org.blockchain_authorized ? "Yes" : "No"}</dd></div>
      </dl>
    </div>
  );
}
