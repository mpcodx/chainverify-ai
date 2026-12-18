"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { useToast } from "@/components/ToastProvider";

export default function BulkUploadPage() {
  const { notify } = useToast();
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api.listOrganizations() });
  const activeOrg = orgs.data?.items[0];
  const [files, setFiles] = useState<FileList | null>(null);
  const [uploading, setUploading] = useState(false);

  const handleBulk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeOrg || !files?.length) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("organization_id", activeOrg.id);
      fd.append("document_type", "certificate");
      Array.from(files).forEach((f) => fd.append("files", f));
      const res = await api.bulkUploadDocuments(fd);
      notify(`Uploaded ${res.length} documents`, "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Bulk upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl rounded-xl border border-slate-200 bg-white p-6">
      <h2 className="text-lg font-semibold text-slate-900">Bulk Document Upload</h2>
      <p className="mt-1 text-sm text-slate-600">Select multiple PDF or image files to upload and fingerprint in a batch.</p>
      <form onSubmit={handleBulk} className="mt-5 space-y-4">
        <input
          type="file"
          multiple
          accept=".pdf,.png,.jpg,.jpeg,.webp"
          onChange={(e) => setFiles(e.target.files)}
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={uploading || !files?.length}
          className="rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          {uploading ? "Uploading..." : "Upload Batch"}
        </button>
      </form>
    </div>
  );
}
