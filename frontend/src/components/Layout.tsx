import { Outlet } from "react-router-dom";
import HealthIndicator from "./HealthIndicator";
import Sidebar from "./Sidebar";

export default function Layout() {
  return (
    <div className="flex h-screen bg-slate-50">
      <Sidebar />
      <main className="flex-1 overflow-y-auto scrollbar-thin">
        <div className="sticky top-0 z-10 flex items-center justify-end border-b border-slate-200 bg-white px-6 py-3">
          <HealthIndicator />
        </div>
        <div className="p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
