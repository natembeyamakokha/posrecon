import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getBreaks } from "../api/client.js";
import BreakCard from "../components/breaks/BreakCard.jsx";
import BreakDetail from "../components/breaks/BreakDetail.jsx";

const Pill = ({ label, active, onClick }) => (
  <button onClick={onClick} style={{
    padding:"5px 14px", borderRadius:20, border:"none", cursor:"pointer",
    fontSize:12, fontWeight:600, transition:"all 0.15s",
    background: active ? "#00C896" : "transparent",
    color: active ? "#060d1a" : "#4a6080",
    outline: active ? "none" : "1px solid #1a2640",
  }}>{label}</button>
);

export default function Breaks() {
  const [statusF, setStatusF] = useState("all");
  const [sevF, setSevF] = useState("all");
  const [selected, setSelected] = useState(null);

  const params = {};
  if (statusF !== "all") params.status = statusF;
  if (sevF !== "all") params.severity = sevF;

  const { data: breaks = [], isLoading } = useQuery({
    queryKey: ["breaks", params],
    queryFn: () => getBreaks(params),
    refetchInterval: 15000,
  });

  return (
    <div>
      <div style={{ marginBottom:20 }}>
        <h1 style={{ fontSize:22, fontWeight:800, color:"#fff", marginBottom:4 }}>Break Queue</h1>
        <div style={{ fontSize:12, color:"#3a5070" }}>
          {breaks.length} breaks · {breaks.filter(b=>b.status==="open").length} open
        </div>
      </div>

      {/* Filters */}
      <div style={{ display:"flex", gap:16, marginBottom:20, flexWrap:"wrap" }}>
        <div style={{ display:"flex", gap:6, alignItems:"center" }}>
          <span style={{ fontSize:11, color:"#3a5070", marginRight:4 }}>Status</span>
          {["all","open","in_review","escalated","resolved"].map(s => (
            <Pill key={s} label={s.replace("_"," ")} active={statusF===s} onClick={()=>setStatusF(s)} />
          ))}
        </div>
        <div style={{ display:"flex", gap:6, alignItems:"center" }}>
          <span style={{ fontSize:11, color:"#3a5070", marginRight:4 }}>Severity</span>
          {["all","critical","high","medium","low"].map(s => (
            <Pill key={s} label={s} active={sevF===s} onClick={()=>setSevF(s)} />
          ))}
        </div>
      </div>

      {/* Content */}
      <div style={{ display:"grid", gridTemplateColumns: selected ? "1fr 1fr" : "1fr", gap:20 }}>
        <div>
          {isLoading ? (
            <div style={{ color:"#3a5070", fontSize:13 }}>Loading breaks…</div>
          ) : breaks.length === 0 ? (
            <div style={{ textAlign:"center", padding:60, color:"#2a3a50", fontSize:14 }}>
              No breaks match your filters.
            </div>
          ) : breaks.map(b => (
            <BreakCard key={b.id} brk={b}
                       selected={selected?.id === b.id}
                       onClick={setSelected} />
          ))}
        </div>
        {selected && (
          <BreakDetail brk={selected} onClose={() => setSelected(null)} />
        )}
      </div>
    </div>
  );
}
