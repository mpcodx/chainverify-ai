"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function UserDashboardPage() {
  const docs = useQuery({ queryKey: ["my-docs"], queryFn: () => api.listDocuments() });

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-lg font-semibold text-slate-900">Your Digital Credentials</h2>
        <p className="mt-1 text-sm text-slate-600">
          View issued credentials, copy verification links, generate QR codes, and manage sharing permissions.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {docs.data?.items.map((doc) => (
          <Link
            key={doc.id}
            href={`/portal/documents/${doc.id}`}
            className="rounded-xl border border-slate-200 bg-white p-5 hover:border-blue-400 transition"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="font-semibold text-slate-900">{doc.title}</div>
              <StatusBadge status={doc.status} />
            </div>
            <div className="mt-2 font-mono text-xs text-slate-500">{doc.public_document_id}</div>
          </Link>
        ))}
        {!docs.isLoading && !docs.data?.items.length && (
          <div className="col-span-full rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            No credentials have been issued to your email address yet.
          </div>
        )}
      </div>
    </div>
  );
}
