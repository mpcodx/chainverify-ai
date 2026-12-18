"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { useToast } from "@/components/ToastProvider";

export default function OrgMembersPage() {
  const { notify } = useToast();
  const qc = useQueryClient();
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api.listOrganizations() });
  const orgId = orgs.data?.items[0]?.id;
  const members = useQuery({
    queryKey: ["members", orgId],
    queryFn: () => api.listMembers(orgId!),
    enabled: Boolean(orgId),
  });
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [roleName, setRoleName] = useState("org_staff");

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgId) return;
    try {
      await api.addMember(orgId, {
        email,
        full_name: fullName,
        role_name: roleName,
        can_issue_documents: true,
        can_revoke_documents: roleName === "org_admin",
      });
      setEmail("");
      setFullName("");
      notify("Member added to organization", "success");
      await qc.invalidateQueries({ queryKey: ["members", orgId] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to invite member", "error");
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleInvite} className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 max-w-lg">
        <h2 className="text-base font-semibold text-slate-900">Add Organization Staff</h2>
        <input required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full Name" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <select value={roleName} onChange={(e) => setRoleName(e.target.value)} className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
          <option value="org_staff">Organization Staff</option>
          <option value="org_admin">Organization Admin</option>
        </select>
        <button type="submit" className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white">Add Member</button>
      </form>

      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">User ID</th><th className="px-4 py-3">Role</th><th className="px-4 py-3">Issue</th><th className="px-4 py-3">Revoke</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {members.data?.map((m) => (
              <tr key={String(m.id)}>
                <td className="px-4 py-3 font-mono text-xs">{String(m.user_id)}</td>
                <td className="px-4 py-3">{String(m.role_name)}</td>
                <td className="px-4 py-3">{m.can_issue_documents ? "Yes" : "No"}</td>
                <td className="px-4 py-3">{m.can_revoke_documents ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
