"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function AdminDocumentsPage() {
  const docs = useQuery({ queryKey: ["admin-docs"], queryFn: () => api.listDocuments() });

  return (
    <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
          <tr><th className="px-4 py-3">Public ID</th><th className="px-4 py-3">Title</th><th className="px-4 py-3">Type</th><th className="px-4 py-3">Status</th></tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {docs.data?.items.map((d) => (
            <tr key={d.id}>
              <td className="px-4 py-3 font-mono text-xs">{d.public_document_id}</td>
              <td className="px-4 py-3 font-medium">{d.title}</td>
              <td className="px-4 py-3">{d.document_type}</td>
              <td className="px-4 py-3"><StatusBadge status={d.status} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
