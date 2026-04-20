import StatusBadge from "../layout/StatusBadge.jsx";
import { format } from "date-fns";

const ACCENT = "#00C896";

export default function BreakCard({ brk, onClick, selected }) {
  const sev = brk.severity || "medium";
  const borderAccent = { critical:"#C0392B", high:"#D4840A", medium:"#B8A000", low:ACCENT }[sev] || ACCENT;

  return (
    <div
      onClick={() => onClick && onClick(brk)}
      style={{
        background: selected ? "#0d1e30" : "#0a1424",
        border: `1px solid ${selected ? ACCENT : "#1a2640"}`,
        borderLeft: `3px solid ${borderAccent}`,
        borderRadius:8,
        padding:"14px 16px",
        cursor:"pointer",
        transition:"all 0.15s",
        marginBottom:8,
      }}
    >
      <div style={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start", gap:12 }}>
        <div style={{ flex:1, minWidth:0 }}>
          <div style={{ display:"flex", gap:8, alignItems:"center", flexWrap:"wrap", marginBottom:6 }}>
            <span style={{ fontFamily:"'IBM Plex Mono',monospace", fontSize:12, color:ACCENT }}>
              {brk.break_ref}
            </span>
            <StatusBadge label={sev} />
            <StatusBadge label={brk.status?.replace("_"," ")} />
          </div>
          <div style={{ fontSize:12, color:"#4a6080", textTransform:"uppercase",
                        letterSpacing:"0.06em", marginBottom:6 }}>
            {brk.break_type?.replace(/_/g," ")}
          </div>
          {brk.description && (
            <div style={{ fontSize:12, color:"#6a8090",
                          overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap",
                          maxWidth:480 }}>
              {brk.description}
            </div>
          )}
        </div>
        <div style={{ textAlign:"right", flexShrink:0 }}>
          <div style={{ fontSize:15, fontWeight:700, color:"#fff",
                        fontFamily:"'IBM Plex Mono',monospace" }}>
            {brk.amount ? `${parseFloat(brk.amount).toLocaleString()} ${brk.currency}` : "—"}
          </div>
          <div style={{ fontSize:10, color:"#3a5070", marginTop:4 }}>
            {brk.cashier_ref} · {brk.terminal_ref}
          </div>
          {brk.event_timestamp && (
            <div style={{ fontSize:10, color:"#2a3a50", marginTop:2 }}>
              {format(new Date(brk.event_timestamp), "HH:mm:ss dd MMM")}
            </div>
          )}
        </div>
      </div>

      {brk.root_cause && (
        <div style={{
          marginTop:10, padding:"8px 12px",
          background:"#060d1a", borderRadius:5,
          borderLeft:`2px solid ${ACCENT}`,
          fontSize:11, color:"#6a8090",
        }}>
          <span style={{ color:ACCENT, fontWeight:600 }}>Root cause: </span>
          {brk.root_cause}
        </div>
      )}

      {brk.video_clip_id && (
        <div style={{ marginTop:8, fontSize:11, color:"#00C896", opacity:0.7 }}>
          ▶ Video evidence attached
        </div>
      )}
    </div>
  );
}
