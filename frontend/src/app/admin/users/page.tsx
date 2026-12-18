"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/services/api";
import { useToast } from "@/components/ToastProvider";

export default function AdminUsersPage() {
  const { notify } = useToast();
  const qc = useQueryClient();
  const users = useQuery({ queryKey: ["admin-users"], queryFn: () => api.listUsers() });

  const toggle = async (id: string, suspended: boolean) => {
    try {
      await api.toggleUserSuspension(id, suspended);
      notify("User status updated", "success");
      await qc.invalidateQueries({ queryKey: ["admin-users"] });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed", "error");
    }
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
          <tr><th className="px-4 py-3">Name</th><th className="px-4 py-3">Email</th><th className="px-4 py-3">Role</th><th className="px-4 py-3">Status</th><th className="px-4 py-3">Action</th></tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {users.data?.items.map((u) => (
            <tr key={u.id}>
              <td className="px-4 py-3 font-medium">{u.full_name}</td>
              <td className="px-4 py-3">{u.email}</td>
              <td className="px-4 py-3">{u.platform_role}</td>
              <td className="px-4 py-3">{u.is_suspended ? "Suspended" : "Active"}</td>
              <td className="px-4 py-3">
                <button
                  type="button"
                  onClick={() => void toggle(u.id, !u.is_suspended)}
                  className="rounded border border-slate-300 px-2.5 py-1 text-xs"
                >
                  {u.is_suspended ? "Activate" : "Suspend"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
