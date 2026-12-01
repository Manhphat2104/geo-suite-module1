import { Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Activity, RefreshCw } from "lucide-react";
import { Sidebar } from "./Sidebar";
import { systemApi } from "../../shared/api/systemApi";
import { StatusBadge } from "../../shared/components/StatusBadge";

export function AppLayout() {
  const healthQuery = useQuery({
    queryKey: ["backend-health"],
    queryFn: () => systemApi.checkHealth(),
  });

  const status = healthQuery.isLoading
    ? "loading"
    : healthQuery.isSuccess && healthQuery.data?.status === "healthy"
    ? "online"
    : "offline";

  return (
    <div className="flex min-h-screen bg-slate-50">
      <Sidebar />

      <div className="flex flex-1 flex-col">
        <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-8">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <Activity className="h-4 w-4 text-indigo-600" />
            <span>Nền tảng Tối ưu hóa Công cụ Tìm kiếm AI (GEO Suite)</span>
          </div>

          <div className="flex items-center gap-3">
            <StatusBadge
              status={status}
              label={
                status === "online"
                  ? "Hệ thống trực tuyến"
                  : status === "loading"
                  ? "Đang kết nối..."
                  : "Mất kết nối máy chủ"
              }
            />
            <button
              onClick={() => healthQuery.refetch()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Làm mới
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
