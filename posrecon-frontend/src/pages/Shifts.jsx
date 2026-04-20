import { useQuery } from "@tanstack/react-query";
import { getShifts } from "../api/client.js";
import StatusBadge from "../components/layout/StatusBadge.jsx";
import MatchRateBar from "../components/charts/MatchRateBar.jsx";
import { format } from "date-fns";

export default function Shifts() {
  const { data: shifts = [], isLoading } = useQuery({
    queryKey:["shifts"], queryFn: getShifts, refetchInterval:20000,
  });

  return (
    <div>
      <div style={{ marginBottom:20 }}>
        <h1 style={{ fontSize:22, fontWeight:800, color:"#fff", marginBottom:4 }}>Shift Monitor</h1>
        <div style={{ fontSize:12, color:"#3a5070" }}>{shifts.length} shifts</div>
      </div>

      <div style={{ background:"#0a1424", border:"1px solid #1a2640",
                    borderRadius:10, overflow:"hidden" }}>
        <table style={{ width:"100%", borderCollapse:"collapse" }}>
          <thead>
            <tr style={{ background:"#060d1a" }}>
              {["Shift","Status","Opened","Closed","Match Rate","Breaks","Risk"].map(h => (
                <th key={h} style={{ padding:"11px 14px", textAlign:"left",
                                     fontSize:10, color:"#3a5070", fontWeight:700,
                                     textTransform:"uppercase", letterSpacing:"0.1em",
                                     borderBottom:"1px solid #1a2640" }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              <tr><td colSpan={7} style={{ padding:30, textAlign:"center", color:"#3a5070" }}>
                Loading shifts…
              </td></tr>
            ) : shifts.map((s, i) => (
              <tr key={s.id || i} style={{
                background: i%2===0 ? "transparent" : "#080f1e",
                borderBottom:"1px solid #0d1828",
              }}>
                <td style={{ padding:"11px 14px", fontFamily:"'IBM Plex Mono',monospace",
                             fontSize:11, color:"#00C896" }}>{s.shift_ref}</td>
                <td style={{ padding:"11px 14px" }}>
                  <StatusBadge label={s.status==="open"?"open_shift":s.status} />
                </td>
                <td style={{ padding:"11px 14px", fontSize:11, color:"#4a6080" }}>
                  {s.opened_at ? format(new Date(s.opened_at),"dd MMM HH:mm") : "—"}
                </td>
                <td style={{ padding:"11px 14px", fontSize:11, color:"#4a6080" }}>
                  {s.closed_at ? format(new Date(s.closed_at),"HH:mm") : "—"}
                </td>
                <td style={{ padding:"11px 14px", minWidth:160 }}>
                  <MatchRateBar value={s.match_rate || 0} risk={s.risk_rating} />
                </td>
                <td style={{ padding:"11px 14px", fontSize:12, fontWeight:600,
                             color: s.break_count>0 ? "#D4840A" : "#00C896" }}>
                  {s.break_count}
                </td>
                <td style={{ padding:"11px 14px" }}>
                  {s.risk_rating && <StatusBadge label={s.risk_rating} />}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
