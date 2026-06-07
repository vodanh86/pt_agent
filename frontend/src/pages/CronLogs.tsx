import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { cronLogs, jobs } from "../lib/api";
import { RefreshCw, Play } from "lucide-react";
import { format } from "date-fns";

const JOB_TYPES = ["morning_care", "weekly_workout", "checklist_reminder", "manual_send"];
const STATUSES = ["success", "failed", "pending", "skipped"];

export default function CronLogs() {
  const [filters, setFilters] = useState<Record<string, string>>({});
  const qc = useQueryClient();

  const { data = [], isFetching } = useQuery({
    queryKey: ["cron-logs", filters],
    queryFn: () => cronLogs.list(filters),
  });

  const runMutation = useMutation({
    mutationFn: (jobType: string) => jobs.run(jobType),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["cron-logs"] }),
  });

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Cron Logs</h1>
        <button
          onClick={() => qc.invalidateQueries({ queryKey: ["cron-logs"] })}
          className="flex items-center gap-2 px-3 py-2 border rounded-lg text-sm hover:bg-gray-50"
        >
          <RefreshCw size={14} className={isFetching ? "animate-spin" : ""} /> Làm mới
        </button>
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <select
          className="border rounded-lg px-3 py-1.5 text-sm"
          value={filters.job_type || ""}
          onChange={(e) => setFilters((f) => ({ ...f, job_type: e.target.value || undefined! }))}
        >
          <option value="">Tất cả job</option>
          {JOB_TYPES.map((j) => <option key={j} value={j}>{j}</option>)}
        </select>
        <select
          className="border rounded-lg px-3 py-1.5 text-sm"
          value={filters.status || ""}
          onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value || undefined! }))}
        >
          <option value="">Tất cả status</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <input
          type="date"
          className="border rounded-lg px-3 py-1.5 text-sm"
          onChange={(e) => setFilters((f) => ({ ...f, from: e.target.value }))}
        />
      </div>

      {/* Run job buttons */}
      <div className="flex gap-2 flex-wrap">
        {JOB_TYPES.filter((j) => j !== "manual_send").map((j) => (
          <button
            key={j}
            onClick={() => runMutation.mutate(j)}
            disabled={runMutation.isPending}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-lg text-xs hover:bg-indigo-100 disabled:opacity-50"
          >
            <Play size={12} /> Chạy {j}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="bg-gray-100 text-left">
              <th className="p-2 border">Thời gian</th>
              <th className="p-2 border">Job</th>
              <th className="p-2 border">Client</th>
              <th className="p-2 border">Status</th>
              <th className="p-2 border">Tin nhắn đã gửi</th>
              <th className="p-2 border">Lỗi</th>
            </tr>
          </thead>
          <tbody>
            {data.map((log: any) => (
              <tr key={log.id} className={log.status === "failed" ? "bg-red-50" : ""}>
                <td className="p-2 border text-xs text-gray-500 whitespace-nowrap">
                  {format(new Date(log.executed_at), "dd/MM HH:mm:ss")}
                </td>
                <td className="p-2 border">
                  <span className="bg-gray-100 rounded px-1.5 py-0.5 text-xs font-mono">{log.job_type}</span>
                </td>
                <td className="p-2 border text-xs">{log.client_id || "—"}</td>
                <td className="p-2 border">
                  <StatusBadge status={log.status} />
                </td>
                <td className="p-2 border max-w-xs">
                  <div className="truncate text-xs text-gray-600" title={log.message_sent}>
                    {log.message_sent || "—"}
                  </div>
                </td>
                <td className="p-2 border text-xs text-red-600">{log.error_msg || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!data.length && <div className="text-center py-8 text-gray-400 text-sm">Không có log</div>}
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    success: "bg-green-100 text-green-700",
    failed: "bg-red-100 text-red-700",
    pending: "bg-yellow-100 text-yellow-700",
    skipped: "bg-gray-100 text-gray-600",
  };
  return <span className={`text-xs rounded px-2 py-0.5 font-medium ${map[status] || "bg-gray-100"}`}>{status}</span>;
}
