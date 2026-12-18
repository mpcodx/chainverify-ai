"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { useToast } from "@/components/ToastProvider";

export default function OrgTemplatesPage() {
  const { notify } = useToast();
  const qc = useQueryClient();
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api.listOrganizations() });
  const orgId = orgs.data?.items[0]?.id;
  const templates = useQuery({
    queryKey: ["templates", orgId],
    queryFn: () => api.listTemplates(orgId!),
    enabled: Boolean(orgId),
  });
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgId) return;
    try {
      await api.createTemplate(orgId, { organization_id: orgId, name, description: desc });
      setName("");
      setDesc("");
      notify("Template created", "success");
      await qc.invalidateQueries({ queryKey: ["templates", orgId] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleCreate} className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 max-w-lg">
        <h2 className="text-base font-semibold text-slate-900">Create Certificate Template</h2>
        <input
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Template Name (e.g. Honours Diploma 2026)"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          value={desc}
          onChange={(e) => setDesc(e.target.value)}
          placeholder="Description"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button type="submit" className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white">
          Save Template
        </button>
      </form>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {templates.data?.map((tpl) => (
          <div key={String(tpl.id)} className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="font-semibold text-slate-900">{String(tpl.name)}</div>
            <div className="mt-1 text-sm text-slate-600">{String(tpl.description || "Standard QR template")}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
