"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { useToast } from "@/components/ToastProvider";

export default function OrgApiKeysPage() {
  const { notify } = useToast();
  const qc = useQueryClient();
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api.listOrganizations() });
  const orgId = orgs.data?.items[0]?.id;
  const keys = useQuery({
    queryKey: ["api-keys", orgId],
    queryFn: () => api.listApiKeys(orgId!),
    enabled: Boolean(orgId),
  });
  const [name, setName] = useState("");
  const [newSecret, setNewSecret] = useState<string | null>(null);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgId) return;
    try {
      const created = await api.createApiKey(orgId, {
        name,
        scopes: "documents:read,documents:issue,verify:read",
      });
      setNewSecret(String(created.plaintext_key || ""));
      setName("");
      notify("API key generated", "success");
      await qc.invalidateQueries({ queryKey: ["api-keys", orgId] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleCreate} className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 max-w-lg">
        <h2 className="text-base font-semibold text-slate-900">Create Organization API Key</h2>
        <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="Key Label (e.g. SIS Production)" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <button type="submit" className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white">Generate Key</button>
        {newSecret && (
          <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs">
            <strong>Copy now (shown once):</strong>
            <div className="mt-1 font-mono break-all">{newSecret}</div>
          </div>
        )}
      </form>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h3 className="text-sm font-semibold text-slate-900">Active API Keys</h3>
        <div className="mt-3 space-y-2">
          {keys.data?.map((k) => (
            <div key={String(k.id)} className="flex items-center justify-between rounded-lg border border-slate-100 p-3 text-sm">
              <div>
                <div className="font-medium">{String(k.name)}</div>
                <div className="font-mono text-xs text-slate-500">{String(k.key_prefix)}...</div>
              </div>
              <span className="text-xs text-slate-500">{String(k.scopes)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
