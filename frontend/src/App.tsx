import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import Clients from "./pages/Clients";
import Reports from "./pages/Reports";
import CronLogs from "./pages/CronLogs";
import { LayoutDashboard, Users, BarChart2, Clock } from "lucide-react";

const qc = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000 } } });

const NAV = [
  { to: "/", label: "Dashboard", icon: <LayoutDashboard size={16} /> },
  { to: "/clients", label: "Khách hàng", icon: <Users size={16} /> },
  { to: "/reports", label: "Báo cáo", icon: <BarChart2 size={16} /> },
  { to: "/cron-logs", label: "Cron Logs", icon: <Clock size={16} /> },
];

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <div className="flex h-screen bg-gray-50">
          <nav className="w-56 bg-white border-r flex flex-col py-4">
            <div className="px-4 mb-6">
              <div className="font-bold text-indigo-600 text-lg">PT Agent</div>
              <div className="text-xs text-gray-400">Admin Panel</div>
            </div>
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.to === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-2.5 text-sm transition-colors ${
                    isActive ? "bg-indigo-50 text-indigo-700 font-medium border-r-2 border-indigo-600" : "text-gray-600 hover:bg-gray-50"
                  }`
                }
              >
                {n.icon} {n.label}
              </NavLink>
            ))}
          </nav>
          <main className="flex-1 overflow-y-auto">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/clients" element={<Clients />} />
              <Route path="/reports" element={<Reports />} />
              <Route path="/cron-logs" element={<CronLogs />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
