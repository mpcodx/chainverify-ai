"use client";

import React from "react";
import {
  Activity,
  Building2,
  Files,
  LayoutDashboard,
  ScrollText,
  Settings,
  Users,
} from "lucide-react";
import { PortalShell } from "@/components/PortalShell";

const NAV_ITEMS = [
  { href: "/admin", label: "Platform Overview", icon: <LayoutDashboard className="h-4 w-4" /> },
  { href: "/admin/organizations", label: "Organizations & KYB", icon: <Building2 className="h-4 w-4" /> },
  { href: "/admin/users", label: "Users", icon: <Users className="h-4 w-4" /> },
  { href: "/admin/documents", label: "All Documents", icon: <Files className="h-4 w-4" /> },
  { href: "/admin/blockchain", label: "Blockchain Monitor", icon: <Activity className="h-4 w-4" /> },
  { href: "/admin/audit-logs", label: "Audit & Security", icon: <ScrollText className="h-4 w-4" /> },
  { href: "/admin/settings", label: "Platform Settings", icon: <Settings className="h-4 w-4" /> },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <PortalShell title="Super Admin Portal" navItems={NAV_ITEMS}>
      {children}
    </PortalShell>
  );
}
