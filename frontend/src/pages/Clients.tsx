import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { clients, messages } from "../lib/api";
import { Send, Plus, ChevronDown, ChevronUp } from "lucide-react";

export default function Clients() {
  const qc = useQueryClient();
  const { data: list = [] } = useQuery({ queryKey: ["clients"], queryFn: clients.list });
  const [expanded, setExpanded] = useState<string | null>(null);
  const [msgDraft, setMsgDraft] = useState<Record<string, string>>({});

  const sendMutation = useMutation({
    mutationFn: ({ id, msg }: { id: string; msg: string }) => messages.send(id, msg),
    onSuccess: (_, { id }) => {
      setMsgDraft((d) => ({ ...d, [id]: "" }));
      alert("Đã gửi tin nhắn");
    },
  });

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Danh sách khách</h1>
        <button className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm">
          <Plus size={14} /> Thêm khách
        </button>
      </div>

      <div className="space-y-2">
        {list.map((c: any) => (
          <div key={c.id} className="border rounded-xl overflow-hidden">
            <div
              className="flex items-center justify-between p-4 cursor-pointer hover:bg-gray-50"
              onClick={() => setExpanded(expanded === c.id ? null : c.id)}
            >
              <div>
                <span className="font-semibold">{c.name}</span>
                <span className="ml-3 text-sm text-gray-500">{c.goal || "Chưa có mục tiêu"}</span>
                {!c.is_active && <span className="ml-2 text-xs bg-gray-200 rounded px-1">Inactive</span>}
              </div>
              {expanded === c.id ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            </div>

            {expanded === c.id && (
              <div className="border-t p-4 bg-gray-50 space-y-4">
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <Info label="Zalo ID" value={c.zalo_id} />
                  <Info label="Group ID" value={c.group_id} />
                  <Info label="Tính cách" value={c.personality} />
                  <Info label="Trạng thái TL" value={c.psychological_state} />
                </div>

                <ClientMeasurements clientId={c.id} />

                <div className="flex gap-2">
                  <input
                    className="flex-1 border rounded-lg px-3 py-2 text-sm"
                    placeholder="Nhập tin nhắn gửi thủ công..."
                    value={msgDraft[c.id] || ""}
                    onChange={(e) => setMsgDraft((d) => ({ ...d, [c.id]: e.target.value }))}
                  />
                  <button
                    onClick={() => sendMutation.mutate({ id: c.id, msg: msgDraft[c.id] || "" })}
                    disabled={!msgDraft[c.id]}
                    className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg text-sm disabled:opacity-40"
                  >
                    <Send size={14} /> Gửi
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function Info({ label, value }: { label: string; value?: string }) {
  return (
    <div>
      <div className="text-xs text-gray-400">{label}</div>
      <div className="text-sm">{value || "—"}</div>
    </div>
  );
}

function ClientMeasurements({ clientId }: { clientId: string }) {
  const { data = [] } = useQuery({ queryKey: ["measurements", clientId], queryFn: () => clients.measurements(clientId) });
  if (!data.length) return <div className="text-sm text-gray-400">Chưa có số đo</div>;
  const latest = data[0];
  return (
    <div className="text-sm">
      <div className="font-medium mb-1">Số đo mới nhất ({latest.recorded_at})</div>
      <div className="flex gap-4 text-gray-600">
        {latest.weight_kg && <span>⚖️ {latest.weight_kg}kg</span>}
        {latest.waist_cm && <span>📏 Eo {latest.waist_cm}cm</span>}
        {latest.chest_cm && <span>Ngực {latest.chest_cm}cm</span>}
      </div>
    </div>
  );
}
