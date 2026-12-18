"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function UserDocumentsPage() {
  const docs = useQuery({ queryKey: ["my-docs"], queryFn: () => api.listDocuments() });

  return (
    <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
          <tr><th className="px-4 py-3">Title</th><th className="px-4 py-3">ID</th><th className="px-4 py-3">Status</th><th className="px-4 py-3">Action</th></tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {docs.data?.items.map((d) => (
            <tr key={d.id}>
              <td className="px-4 py-3 font-medium">{d.title}</td>
              <td className="px-4 py-3 font-mono text-xs">{d.public_document_id}</td>
              <td className="px-4 py-3"><StatusBadge status={d.status} /></td>
              <td className="px-4 py-3">
                <Link href={`/portal/documents/${d.id}`} className="text-blue-600 hover:underline">
                  View & Share
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
