import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getCashiers, getShifts, getTimeline } from "../api/client.js";
import CashierTimeline from "../components/cashier/CashierTimeline.jsx";

const ACCENT = "#00C896";

export default function Cashiers() {
  const [selCashier, setSelCashier] = useState(null);
  const [selShift, setSelShift]     = useState(null);

  const { data: cashiers = [] } = useQuery({ queryKey:["cashiers"], queryFn: getCashiers });
  const { data: shifts = [] }   = useQuery({ queryKey:["shifts"],   queryFn: getShifts });

  const { data: timeline, isLoading: tlLoading } = useQuery({
    queryKey: ["timeline", selCashier, selShift],
    queryFn: () => getTimeline(selCashier, selShift),
    enabled: !!selCashier,
  });

  const sel = { background:"#060d1a", border:"1px solid #1a2640", borderRadius:6,
                color:"#c0d0e8", padding:"9px 12px", fontSize:13, outline:"none", width:"100%" };

  return (
    <div>
      <div style={{ marginBottom:20 }}>
        <h1 style={{ fontSize:22, fontWeight:800, color:"#fff", marginBottom:4 }}>Cashier Activity</h1>
        <div style={{ fontSize:12, color:"#3a5070" }}>Transaction timeline per cashier per shift</div>
      </div>

      {/* Selectors */}
      <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:14, marginBottom:24, maxWidth:600 }}>
        <div>
          <label style={{ fontSize:11, color:"#3a5070", display:"block", marginBottom:6,
                          textTransform:"uppercase", letterSpacing:"0.08em" }}>Cashier</label>
          <select value={selCashier || ""} onChange={e => setSelCashier(e.target.value)} style={sel}>
            <option value="">Select cashier…</option>
            {cashiers.map(c => (
              <option key={c.id} value={c.cashier_ref}>{c.full_name} ({c.cashier_ref})</option>
            ))}
          </select>
        </div>
        <div>
          <label style={{ fontSize:11, color:"#3a5070", display:"block", marginBottom:6,
                          textTransform:"uppercase", letterSpacing:"0.08em" }}>Shift (optional)</label>
          <select value={selShift || ""} onChange={e => setSelShift(e.target.value || null)} style={sel}>
            <option value="">All shifts</option>
            {shifts.map(s => (
              <option key={s.id} value={s.id}>{s.shift_ref}</option>
            ))}
          </select>
        </div>
      </div>

      {tlLoading ? (
        <div style={{ color:"#3a5070", fontSize:13 }}>Loading timeline…</div>
      ) : (
        <CashierTimeline timeline={timeline} />
      )}
    </div>
  );
}
