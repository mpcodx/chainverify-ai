"use client";

import React from "react";
import { Files, History, LayoutDashboard, User } from "lucide-react";
import { PortalShell } from "@/components/PortalShell";

const NAV_ITEMS = [
  { href: "/portal", label: "Dashboard", icon: <LayoutDashboard className="h-4 w-4" /> },
  { href: "/portal/documents", label: "My Documents", icon: <Files className="h-4 w-4" /> },
  { href: "/portal/history", label: "Verification History", icon: <History className="h-4 w-4" /> },
  { href: "/portal/profile", label: "Profile & Alerts", icon: <User className="h-4 w-4" /> },
];

export default function UserPortalLayout({ children }: { children: React.ReactNode }) {
  return (
    <PortalShell title="Credential Wallet" navItems={NAV_ITEMS}>
      {children}
    </PortalShell>
  );
}
