import { useQuery } from "@tanstack/react-query";
import { getDashboard } from "../api/client.js";
import StatusBadge from "../components/layout/StatusBadge.jsx";
import MatchRateBar from "../components/charts/MatchRateBar.jsx";
import { format } from "date-fns";

const ACCENT = "#00C896";

function StatCard({ label, value, sub, accent = ACCENT }) {
  return (
    <div style={{
      background:"#0a1424", border:`1px solid #1a2640`,
      borderTop:`2px solid ${accent}`, borderRadius:8,
      padding:"16px 20px", flex:1, minWidth:120,
    }}>
      <div style={{ fontSize:10, color:"#3a5070", textTransform:"uppercase",
                    letterSpacing:"0.1em", marginBottom:8 }}>{label}</div>
      <div style={{ fontSize:30, fontWeight:800, color:"#fff",
                    fontFamily:"'IBM Plex Mono',monospace", lineHeight:1 }}>{value}</div>
      {sub && <div style={{ fontSize:11, color:"#3a5070", marginTop:6 }}>{sub}</div>}
    </div>
  );
}

export default function Dashboard() {
  const { data, isLoading } = useQuery({ queryKey:["dashboard"], queryFn:getDashboard, refetchInterval:30000 });

  if (isLoading) return <div style={{ color:"#3a5070", fontSize:14 }}>Loading dashboard…</div>;

  return (
    <div style={{ display:"flex", flexDirection:"column", gap:24 }}>
      <div>
        <h1 style={{ fontSize:22, fontWeight:800, color:"#fff", marginBottom:4 }}>Dashboard</h1>
        <div style={{ fontSize:12, color:"#3a5070" }}>Live reconciliation health overview</div>
      </div>

      {/* Stats */}
      <div style={{ display:"flex", gap:14, flexWrap:"wrap" }}>
        <StatCard label="Open Breaks"     value={data?.open_breaks ?? 0}     accent="#C0392B" />
        <StatCard label="Critical Breaks" value={data?.critical_breaks ?? 0} accent="#C0392B" />
        <StatCard label="Total Shifts"    value={data?.total_shifts ?? 0}    accent={ACCENT} />
        <StatCard label="Active Today"    value={data?.recent_sessions?.length ?? 0} accent={ACCENT} />
      </div>

      {/* Recent sessions */}
      <div style={{ background:"#0a1424", border:"1px solid #1a2640", borderRadius:10, overflow:"hidden" }}>
        <div style={{ padding:"14px 18px", borderBottom:"1px solid #1a2640",
                      fontSize:12, fontWeight:700, color:"#6a8090",
                      textTransform:"uppercase", letterSpacing:"0.1em" }}>
          Recent Recon Sessions
        </div>
        {(!data?.recent_sessions?.length) ? (
          <div style={{ padding:30, textAlign:"center", color:"#2a3a50", fontSize:13 }}>
            No sessions yet.
          </div>
        ) : data.recent_sessions.map((s, i) => (
          <div key={s.session_ref || i} style={{
            padding:"13px 18px",
            borderBottom: i < data.recent_sessions.length - 1 ? "1px solid #0d1828" : "none",
            display:"flex", alignItems:"center", gap:16,
          }}>
            <div style={{ flex:1, minWidth:0 }}>
              <div style={{ fontFamily:"'IBM Plex Mono',monospace", fontSize:12,
                            color:ACCENT, overflow:"hidden", textOverflow:"ellipsis",
                            whiteSpace:"nowrap" }}>{s.session_ref}</div>
              <div style={{ fontSize:11, color:"#3a5070", marginTop:3 }}>
                {s.started_at ? format(new Date(s.started_at), "dd MMM HH:mm") : ""}
              </div>
            </div>
            <div style={{ width:160, flexShrink:0 }}>
              <MatchRateBar value={s.match_rate || 0} />
            </div>
            <div style={{ fontSize:12, color: s.break_count > 0 ? "#D4840A" : ACCENT,
                          fontWeight:600, minWidth:70, textAlign:"right" }}>
              {s.break_count} breaks
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
