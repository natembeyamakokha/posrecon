import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getShifts, getShiftReport } from "../api/client.js";
import StatusBadge from "../components/layout/StatusBadge.jsx";
import MatchRateBar from "../components/charts/MatchRateBar.jsx";
import BreakSeverityPie from "../components/charts/BreakSeverityPie.jsx";

const ACCENT = "#00C896";

export default function Reports() {
  const [selShift, setSelShift] = useState(null);

  const { data: shifts = [] } = useQuery({ queryKey:["shifts"], queryFn: getShifts });
  const { data: report, isLoading } = useQuery({
    queryKey: ["report", selShift],
    queryFn:  () => getShiftReport(selShift),
    enabled:  !!selShift,
  });

  return (
    <div>
      <div style={{ marginBottom:20 }}>
        <h1 style={{ fontSize:22, fontWeight:800, color:"#fff", marginBottom:4 }}>Shift Reports</h1>
        <div style={{ fontSize:12, color:"#3a5070" }}>Detailed reconciliation report per shift</div>
      </div>

      {/* Shift selector */}
      <div style={{ maxWidth:400, marginBottom:24 }}>
        <select value={selShift || ""} onChange={e => setSelShift(e.target.value || null)}
                style={{ width:"100%", background:"#060d1a", border:"1px solid #1a2640",
                         borderRadius:6, color:"#c0d0e8", padding:"10px 14px",
                         fontSize:13, outline:"none" }}>
          <option value="">Select a shift to view report…</option>
          {shifts.map(s => <option key={s.id} value={s.id}>{s.shift_ref}</option>)}
        </select>
      </div>

      {isLoading && <div style={{ color:"#3a5070", fontSize:13 }}>Loading report…</div>}

      {report && (
        <div style={{ display:"flex", flexDirection:"column", gap:20 }}>
          {/* Header */}
          <div style={{ background:"#0a1424", border:"1px solid #1a2640", borderRadius:10,
                        padding:20 }}>
            <div style={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start",
                          marginBottom:16 }}>
              <div>
                <div style={{ fontFamily:"'IBM Plex Mono',monospace", fontSize:16,
                              color:ACCENT, marginBottom:6 }}>{report.shift_ref}</div>
                <div style={{ display:"flex", gap:8 }}>
                  <StatusBadge label={report.status === "open" ? "open_shift" : report.status} size="md" />
                  {report.risk_rating && <StatusBadge label={report.risk_rating} size="md" />}
                </div>
              </div>
              <div style={{ textAlign:"right" }}>
                <div style={{ fontSize:11, color:"#3a5070", marginBottom:3 }}>Match Rate</div>
                <div style={{ fontSize:28, fontWeight:800, color:
                              report.match_rate >= 95 ? "#00C896" : report.match_rate >= 85 ? "#FFD43B" : "#FF6B6B",
                              fontFamily:"'IBM Plex Mono',monospace" }}>
                  {report.match_rate?.toFixed(1)}%
                </div>
              </div>
            </div>

            <div style={{ display:"grid", gridTemplateColumns:"repeat(4,1fr)", gap:10 }}>
              {[
                ["Transactions",   report.total_transactions],
                ["Breaks",         report.break_count],
                ["Opening Float",  `KES ${parseFloat(report.opening_float||0).toLocaleString()}`],
                ["Closing Float",  `KES ${parseFloat(report.closing_float||0).toLocaleString()}`],
              ].map(([k,v]) => (
                <div key={k} style={{ background:"#060d1a", borderRadius:6, padding:"10px 12px" }}>
                  <div style={{ fontSize:10, color:"#3a5070", textTransform:"uppercase",
                                letterSpacing:"0.08em", marginBottom:3 }}>{k}</div>
                  <div style={{ fontSize:16, fontWeight:700, color:"#c0d0e8",
                                fontFamily:"'IBM Plex Mono',monospace" }}>{v}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Breaks + chart */}
          <div style={{ display:"grid", gridTemplateColumns:"1fr 240px", gap:20 }}>
            <div style={{ background:"#0a1424", border:"1px solid #1a2640",
                          borderRadius:10, overflow:"hidden" }}>
              <div style={{ padding:"13px 16px", borderBottom:"1px solid #1a2640",
                            fontSize:12, fontWeight:700, color:"#6a8090",
                            textTransform:"uppercase", letterSpacing:"0.1em" }}>
                Breaks ({report.breaks?.length || 0})
              </div>
              {(report.breaks || []).map((b, i) => (
                <div key={b.break_ref || i} style={{
                  padding:"11px 16px",
                  borderBottom: i < report.breaks.length-1 ? "1px solid #0d1828" : "none",
                  display:"flex", alignItems:"center", gap:12,
                }}>
                  <div style={{ flex:1, minWidth:0 }}>
                    <div style={{ display:"flex", gap:8, marginBottom:4 }}>
                      <span style={{ fontFamily:"'IBM Plex Mono',monospace",
                                     fontSize:11, color:ACCENT }}>{b.break_ref}</span>
                      <StatusBadge label={b.severity} />
                      <StatusBadge label={b.status} />
                    </div>
                    <div style={{ fontSize:11, color:"#4a6080",
                                  textTransform:"uppercase", letterSpacing:"0.05em" }}>
                      {b.break_type?.replace(/_/g," ")}
                    </div>
                    {b.root_cause && (
                      <div style={{ fontSize:11, color:"#6a8090", marginTop:3 }}>{b.root_cause}</div>
                    )}
                  </div>
                  {b.amount && (
                    <div style={{ fontSize:13, fontWeight:700, color:"#c0d0e8",
                                  fontFamily:"'IBM Plex Mono',monospace", flexShrink:0 }}>
                      {parseFloat(b.amount).toLocaleString()} KES
                    </div>
                  )}
                </div>
              ))}
              {(!report.breaks || !report.breaks.length) && (
                <div style={{ padding:30, textAlign:"center", color:"#2a3a50", fontSize:13 }}>
                  No breaks detected.
                </div>
              )}
            </div>

            <div style={{ background:"#0a1424", border:"1px solid #1a2640",
                          borderRadius:10, padding:16 }}>
              <div style={{ fontSize:12, fontWeight:700, color:"#6a8090",
                            textTransform:"uppercase", letterSpacing:"0.1em", marginBottom:12 }}>
                By Severity
              </div>
              <BreakSeverityPie data={report.recon_session?.summary?.breaks_by_severity || {}} />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
