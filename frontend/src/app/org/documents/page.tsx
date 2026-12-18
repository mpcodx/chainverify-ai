"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { api } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function OrgDocumentsPage() {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");

  const docsQuery = useQuery({
    queryKey: ["documents", search, status],
    queryFn: () => api.listDocuments({ search: search || undefined, status: status || undefined }),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-1 items-center gap-3 max-w-xl">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search title, ID, certificate number..."
              className="w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 py-2 text-sm"
            />
          </div>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="uploaded">Uploaded</option>
            <option value="pending_chain">Pending Chain</option>
            <option value="issued">Issued</option>
            <option value="revoked">Revoked</option>
            <option value="failed">Failed</option>
          </select>
        </div>
        <Link
          href="/org/issue"
          className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-medium text-white"
        >
          Upload & Issue
        </Link>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Document</th>
              <th className="px-4 py-3">Public ID</th>
              <th className="px-4 py-3">Owner</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {docsQuery.data?.items.map((doc) => (
              <tr key={doc.id} className="hover:bg-slate-50">
                <td className="px-4 py-3 font-medium text-slate-900">{doc.title}</td>
                <td className="px-4 py-3 font-mono text-xs text-slate-600">{doc.public_document_id}</td>
                <td className="px-4 py-3 text-slate-600">{doc.owner_email || "—"}</td>
                <td className="px-4 py-3"><StatusBadge status={doc.status} /></td>
                <td className="px-4 py-3">
                  <Link href={`/org/documents/${doc.id}`} className="font-medium text-blue-600 hover:underline">
                    Manage
                  </Link>
                </td>
              </tr>
            ))}
            {!docsQuery.isLoading && !docsQuery.data?.items.length && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                  No documents match your filter.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
