const riskColor = r => ({ GREEN:"#00C896", AMBER:"#FFD43B", AMBER_HIGH:"#FFA94D", RED:"#FF6B6B" }[r] || "#00C896");

export default function MatchRateBar({ value = 0, risk }) {
  const color = risk ? riskColor(risk) : value >= 95 ? "#00C896" : value >= 85 ? "#FFD43B" : "#FF6B6B";
  return (
    <div style={{ display:"flex", alignItems:"center", gap:10 }}>
      <div style={{ flex:1, background:"#0a1424", borderRadius:4, height:6, overflow:"hidden" }}>
        <div style={{ width:`${Math.min(value,100)}%`, height:"100%",
                      background:color, borderRadius:4, transition:"width 0.6s ease" }} />
      </div>
      <span style={{ fontSize:13, fontWeight:700, color, minWidth:44,
                     fontFamily:"'IBM Plex Mono',monospace", textAlign:"right" }}>
        {value.toFixed(1)}%
      </span>
    </div>
  );
}
