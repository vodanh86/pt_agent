import { useQuery } from "@tanstack/react-query";
import { reports, jobs } from "../lib/api";
import { AlertTriangle, CheckCircle, Users, Zap } from "lucide-react";

export default function Dashboard() {
  const { data: summary = [] } = useQuery({ queryKey: ["summary"], queryFn: () => reports.summary() });
  const { data: jobList = [] } = useQuery({ queryKey: ["jobs"], queryFn: () => jobs.list() });

  const red = summary.filter((c: any) => c.score < 60).length;
  const yellow = summary.filter((c: any) => c.score >= 60 && c.score < 75).length;
  const avg = summary.length ? (summary.reduce((s: number, c: any) => s + c.score, 0) / summary.length).toFixed(1) : 0;

  async function runJob(jobType: string) {
    await jobs.run(jobType);
    alert(`Job "${jobType}" đã chạy xong`);
  }

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard icon={<Users size={20} />} label="Tổng khách" value={summary.length} color="blue" />
        <StatCard icon={<AlertTriangle size={20} />} label="Cần chú ý (đỏ)" value={red} color="red" />
        <StatCard icon={<AlertTriangle size={20} />} label="Cảnh báo (vàng)" value={yellow} color="yellow" />
        <StatCard icon={<CheckCircle size={20} />} label="Điểm HL TB" value={avg} color="green" />
      </div>

      <div>
        <h2 className="text-lg font-semibold mb-3">Chạy job thủ công</h2>
        <div className="flex gap-3 flex-wrap">
          {jobList.map((j: any) => (
            <button
              key={j.job_type}
              onClick={() => runJob(j.job_type)}
              className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 text-sm"
            >
              <Zap size={14} /> {j.job_type}
            </button>
          ))}
        </div>
      </div>

      <div>
        <h2 className="text-lg font-semibold mb-3">Điểm hài lòng hôm nay</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="bg-gray-100">
                <th className="text-left p-2 border">Khách</th>
                <th className="p-2 border">Điểm HL</th>
                <th className="p-2 border">Bữa ăn</th>
                <th className="p-2 border">Streak tập</th>
                <th className="p-2 border">Checklist</th>
              </tr>
            </thead>
            <tbody>
              {summary.map((c: any) => (
                <tr key={c.client_id} className={c.score < 60 ? "bg-red-50" : c.score < 75 ? "bg-yellow-50" : ""}>
                  <td className="p-2 border font-medium">{c.client_name}</td>
                  <td className={`p-2 border text-center font-bold ${c.score < 60 ? "text-red-600" : "text-green-600"}`}>
                    {c.score.toFixed(1)}
                  </td>
                  <td className="p-2 border text-center">{c.meal_response_rate.toFixed(0)}%</td>
                  <td className="p-2 border text-center">{c.workout_streak.toFixed(0)}%</td>
                  <td className="p-2 border text-center">{c.checklist_completion.toFixed(0)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: any; color: string }) {
  const colors: Record<string, string> = {
    blue: "bg-blue-50 text-blue-700",
    red: "bg-red-50 text-red-700",
    yellow: "bg-yellow-50 text-yellow-700",
    green: "bg-green-50 text-green-700",
  };
  return (
    <div className={`rounded-xl p-4 ${colors[color]}`}>
      <div className="flex items-center gap-2 mb-1 opacity-70">{icon}<span className="text-xs">{label}</span></div>
      <div className="text-3xl font-bold">{value}</div>
    </div>
  );
}
