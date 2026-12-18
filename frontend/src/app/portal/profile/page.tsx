"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/services/api";

export default function UserProfilePage() {
  const { user } = useAuth();
  const notifications = useQuery({
    queryKey: ["my-notifications"],
    queryFn: () => api.listNotifications(),
  });

  return (
    <div className="space-y-6 max-w-2xl">
      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-2">
        <h2 className="text-lg font-semibold text-slate-900">Account Profile</h2>
        <div className="text-sm text-slate-700">Name: {user?.full_name}</div>
        <div className="text-sm text-slate-700">Email: {user?.email}</div>
        <div className="text-sm text-slate-700">Verified: {user?.is_verified ? "Yes" : "Pending"}</div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-3">
        <h3 className="text-sm font-semibold text-slate-900">Recent Notifications</h3>
        {notifications.data?.length ? (
          notifications.data.map((n) => (
            <div key={String(n.id)} className="rounded-lg border border-slate-100 p-3 text-sm">
              <div className="font-medium text-slate-900">{String(n.subject)}</div>
              <div className="text-xs text-slate-500">{String(n.notification_type)} • {String(n.delivery_status)}</div>
            </div>
          ))
        ) : (
          <div className="text-sm text-slate-500">No notifications yet.</div>
        )}
      </div>
    </div>
  );
}
