"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

export default function AdminOrganizationsPage() {
  const { notify } = useToast();
  const qc = useQueryClient();
  const orgs = useQuery({ queryKey: ["admin-orgs"], queryFn: () => api.listOrganizations() });

  const handleApprove = async (orgId: string, approved: boolean) => {
    try {
      await api.approveOrganization(orgId, {
        approved,
        notes: approved ? "Approved by Super Admin" : "Rejected during KYB review",
      });
      notify(`Organization ${approved ? "approved" : "rejected"}`, "success");
      await qc.invalidateQueries({ queryKey: ["admin-orgs"] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Action failed", "error");
    }
  };

  const handleSuspend = async (orgId: string, suspended: boolean) => {
    try {
      await api.suspendOrganization(orgId, {
        suspended,
        reason: suspended ? "Suspended by Super Admin" : "Reinstated by Super Admin",
      });
      notify(suspended ? "Organization suspended" : "Organization reinstated", "info");
      await qc.invalidateQueries({ queryKey: ["admin-orgs"] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Action failed", "error");
    }
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
          <tr>
            <th className="px-4 py-3">Organization</th>
            <th className="px-4 py-3">Contact</th>
            <th className="px-4 py-3">KYB Status</th>
            <th className="px-4 py-3">On-Chain</th>
            <th className="px-4 py-3">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {orgs.data?.items.map((org) => (
            <tr key={org.id}>
              <td className="px-4 py-3 font-medium text-slate-900">{org.name}</td>
              <td className="px-4 py-3 text-slate-600">{org.contact_email}</td>
              <td className="px-4 py-3"><StatusBadge status={org.verification_status} /></td>
              <td className="px-4 py-3">{org.blockchain_authorized ? "Authorized" : "No"}</td>
              <td className="px-4 py-3 flex gap-2">
                {org.verification_status !== "approved" && (
                  <button
                    type="button"
                    onClick={() => void handleApprove(org.id, true)}
                    className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-medium text-white"
                  >
                    Approve
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => void handleSuspend(org.id, !org.is_suspended)}
                  className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700"
                >
                  {org.is_suspended ? "Reinstate" : "Suspend"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
