import { format } from "date-fns";
import StatusBadge from "../layout/StatusBadge.jsx";

const ACCENT = "#00C896";
const TYPE_COLOR = {
  sale_complete: "#00C896",
  void:          "#C0392B",
  drawer_open:   "#D4840A",
  shift_open:    "#9B59B6",
  shift_close:   "#4a6080",
};

export default function CashierTimeline({ timeline }) {
  if (!timeline) return <div style={{ color:"#3a5070", fontSize:13 }}>Select a cashier to view timeline.</div>;

  const { transactions = [], breaks = [], cashier_ref, transaction_count, break_count } = timeline;

  return (
    <div>
      {/* Header */}
      <div style={{ display:"flex", gap:16, marginBottom:20 }}>
        {[
          ["Cashier",      cashier_ref],
          ["Transactions", transaction_count],
          ["Breaks",       break_count],
        ].map(([k,v]) => (
          <div key={k} style={{ background:"#0a1424", border:"1px solid #1a2640",
                                borderRadius:8, padding:"12px 16px", flex:1 }}>
            <div style={{ fontSize:10, color:"#3a5070", textTransform:"uppercase",
                          letterSpacing:"0.1em", marginBottom:4 }}>{k}</div>
            <div style={{ fontSize:22, fontWeight:800, color:"#fff",
                          fontFamily:"'IBM Plex Mono',monospace" }}>{v}</div>
          </div>
        ))}
      </div>

      {/* Timeline */}
      <div style={{ position:"relative" }}>
        <div style={{ position:"absolute", left:19, top:0, bottom:0,
                      width:1, background:"#1a2640" }} />
        {transactions.map((txn, i) => {
          const color = TYPE_COLOR[txn.event_type] || "#4a6080";
          const relBreak = breaks.find(b => b.transaction_ref === txn.receipt_ref);
          return (
            <div key={txn.id || i} style={{ display:"flex", gap:14, marginBottom:12,
                                            position:"relative" }}>
              <div style={{
                width:10, height:10, borderRadius:"50%", flexShrink:0,
                background: relBreak ? "#C0392B" : color,
                border:`2px solid ${relBreak ? "#C0392B" : color}`,
                marginTop:5, zIndex:1,
                boxShadow: relBreak ? "0 0 8px #C0392B" : "none",
              }} />
              <div style={{ flex:1, background:"#0a1424", border:`1px solid ${relBreak ? "#3a0810" : "#1a2640"}`,
                            borderRadius:7, padding:"10px 14px" }}>
                <div style={{ display:"flex", justifyContent:"space-between",
                               alignItems:"center", marginBottom:4 }}>
                  <div style={{ display:"flex", gap:8, alignItems:"center" }}>
                    <span style={{ fontSize:11, color, textTransform:"uppercase",
                                   letterSpacing:"0.06em" }}>
                      {txn.event_type?.replace(/_/g," ")}
                    </span>
                    {relBreak && <StatusBadge label={relBreak.severity} />}
                  </div>
                  <span style={{ fontSize:11, color:"#2a3a50",
                                 fontFamily:"'IBM Plex Mono',monospace" }}>
                    {txn.timestamp ? format(new Date(txn.timestamp), "HH:mm:ss") : ""}
                  </span>
                </div>
                <div style={{ display:"flex", justifyContent:"space-between" }}>
                  <span style={{ fontSize:11, color:"#3a5070",
                                 fontFamily:"'IBM Plex Mono',monospace" }}>
                    {txn.receipt_ref}
                  </span>
                  <span style={{ fontSize:13, fontWeight:700, color: txn.is_void ? "#C0392B" : "#c0d0e8",
                                 fontFamily:"'IBM Plex Mono',monospace" }}>
                    {txn.amount ? `${parseFloat(txn.amount).toLocaleString()} KES` : ""}
                    {txn.is_void && <span style={{ fontSize:10, marginLeft:6 }}>[VOID]</span>}
                  </span>
                </div>
                {relBreak && (
                  <div style={{ marginTop:6, fontSize:11, color:"#8a4040" }}>
                    ⚠ {relBreak.break_type?.replace(/_/g," ")}
                  </div>
                )}
              </div>
            </div>
          );
        })}
        {transactions.length === 0 && (
          <div style={{ color:"#2a3a50", fontSize:13, padding:"20px 40px" }}>
            No transactions for this shift.
          </div>
        )}
      </div>
    </div>
  );
}
