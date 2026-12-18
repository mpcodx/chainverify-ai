"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { useToast } from "@/components/ToastProvider";

export default function IssueDocumentPage() {
  const router = useRouter();
  const { notify } = useToast();
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api.listOrganizations() });
  const activeOrg = orgs.data?.items[0];

  const [title, setTitle] = useState("");
  const [docType, setDocType] = useState("degree_certificate");
  const [ownerEmail, setOwnerEmail] = useState("");
  const [ownerName, setOwnerName] = useState("");
  const [certNumber, setCertNumber] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleUploadAndIssue = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeOrg || !file) return;
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append("organization_id", activeOrg.id);
      fd.append("title", title);
      fd.append("document_type", docType);
      if (ownerEmail) fd.append("owner_email", ownerEmail);
      if (ownerName) fd.append("owner_name", ownerName);
      if (certNumber) fd.append("certificate_number", certNumber);
      fd.append("file", file);

      const uploaded = await api.uploadDocument(fd);
      if (activeOrg.verification_status === "approved") {
        await api.issueDocument({ document_id: uploaded.id });
        notify("Document uploaded and salted commitment issued!", "success");
      } else {
        notify("Document uploaded. Organization KYB approval is required before issuance.", "info");
      }
      router.push(`/org/documents/${uploaded.id}`);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Upload failed", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl rounded-xl border border-slate-200 bg-white p-6">
      <h2 className="text-lg font-semibold text-slate-900">Upload & Issue Credential</h2>
      <p className="mt-1 text-sm text-slate-600">
        Files are validated by magic bytes, encrypted at rest, hashed with SHA-256 + 32-byte salt,
        and anchored to DocumentRegistry.sol.
      </p>

      <form onSubmit={handleUploadAndIssue} className="mt-6 space-y-4">
        <div>
          <label className="block text-sm font-medium text-slate-700">Document Title</label>
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            placeholder="Bachelor of Science in Computer Science"
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700">Document Type</label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="degree_certificate">Degree Certificate</option>
              <option value="educational_certificate">Educational Certificate</option>
              <option value="employment_certificate">Employment Certificate</option>
              <option value="training_certificate">Training Certificate</option>
              <option value="identity_document">Identity Document</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Certificate Number</label>
            <input
              value={certNumber}
              onChange={(e) => setCertNumber(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="CERT-2026-0042"
            />
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700">Recipient Name</label>
            <input
              value={ownerName}
              onChange={(e) => setOwnerName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Recipient Email</label>
            <input
              type="email"
              value={ownerEmail}
              onChange={(e) => setOwnerEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700">
            Document File (PDF, PNG, JPG, WebP)
          </label>
          <input
            required
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.webp"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={submitting || !activeOrg || !file}
          className="rounded-lg bg-navy-900 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
        >
          {submitting ? "Processing..." : "Upload & Issue"}
        </button>
      </form>
    </div>
  );
}
