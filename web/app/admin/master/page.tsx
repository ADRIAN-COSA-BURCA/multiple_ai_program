"use client";

import { MasterDashboard } from "@/components/admin/MasterDashboard";
import { RoleGuard } from "@/components/layout/RoleGuard";

export default function AdminMasterPage() {
  return (
    <RoleGuard allow={["admin"]}>
      <MasterDashboard />
    </RoleGuard>
  );
}
