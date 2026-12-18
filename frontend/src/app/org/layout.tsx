"use client";

import React from "react";
import {
  BarChart3,
  FilePlus2,
  Files,
  FolderUp,
  KeyRound,
  LayoutDashboard,
  LayoutTemplate,
  Settings,
  Users,
} from "lucide-react";
import { PortalShell } from "@/components/PortalShell";

const NAV_ITEMS = [
  { href: "/org", label: "Dashboard", icon: <LayoutDashboard className="h-4 w-4" /> },
  { href: "/org/documents", label: "Documents", icon: <Files className="h-4 w-4" /> },
  { href: "/org/issue", label: "Issue Document", icon: <FilePlus2 className="h-4 w-4" /> },
  { href: "/org/bulk-upload", label: "Bulk Upload", icon: <FolderUp className="h-4 w-4" /> },
  { href: "/org/templates", label: "Templates", icon: <LayoutTemplate className="h-4 w-4" /> },
  { href: "/org/members", label: "Members", icon: <Users className="h-4 w-4" /> },
  { href: "/org/api-keys", label: "API Keys", icon: <KeyRound className="h-4 w-4" /> },
  { href: "/org/reports", label: "Reports", icon: <BarChart3 className="h-4 w-4" /> },
  { href: "/org/settings", label: "Settings", icon: <Settings className="h-4 w-4" /> },
];

export default function OrgLayout({ children }: { children: React.ReactNode }) {
  return (
    <PortalShell title="Organization Portal" navItems={NAV_ITEMS}>
      {children}
    </PortalShell>
  );
}
