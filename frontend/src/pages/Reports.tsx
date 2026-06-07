import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { reports } from "../lib/api";
import { Download } from "lucide-react";
import { format } from "date-fns";

export default function Reports() {
  const [date, setDate] = useState(format(new Date(), "yyyy-MM-dd"));
  const { data: summary = [] } = useQuery({
    queryKey: ["summary", date],
    queryFn: () => reports.summary(date),
  });

  async function downloadExcel() {
    const blob = await reports.exportExcel(date);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `bao-cao-${date}.xlsx`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Báo cáo</h1>
        <div className="flex items-center gap-3">
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm"
          />
          <button
            onClick={downloadExcel}
            className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg text-sm"
          >
            <Download size={14} /> Xuất Excel
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="bg-gray-100 text-center">
              <th className="text-left p-2 border">Khách</th>
              <th className="p-2 border">Điểm HL</th>
              <th className="p-2 border">Phản hồi bữa ăn</th>
              <th className="p-2 border">Streak tập</th>
              <th className="p-2 border">Checklist</th>
              <th className="p-2 border">Tốc độ PH</th>
            </tr>
          </thead>
          <tbody>
            {summary.map((c: any) => (
              <tr key={c.client_id} className={c.score < 60 ? "bg-red-50" : c.score < 75 ? "bg-yellow-50" : ""}>
                <td className="p-2 border font-medium">{c.client_name}</td>
                <td className={`p-2 border text-center font-bold ${c.score < 60 ? "text-red-600" : "text-green-700"}`}>
                  {c.score.toFixed(1)}
                </td>
                <td className="p-2 border text-center">{c.meal_response_rate.toFixed(0)}%</td>
                <td className="p-2 border text-center">{c.workout_streak.toFixed(0)}%</td>
                <td className="p-2 border text-center">{c.checklist_completion.toFixed(0)}%</td>
                <td className="p-2 border text-center">{c.response_speed.toFixed(0)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex gap-4 text-xs text-gray-500">
        <span className="flex items-center gap-1"><span className="w-3 h-3 bg-red-100 rounded inline-block"></span> Điểm &lt; 60</span>
        <span className="flex items-center gap-1"><span className="w-3 h-3 bg-yellow-100 rounded inline-block"></span> Điểm 60–75</span>
        <span className="flex items-center gap-1"><span className="w-3 h-3 bg-white border rounded inline-block"></span> Điểm ≥ 75</span>
      </div>
    </div>
  );
}
