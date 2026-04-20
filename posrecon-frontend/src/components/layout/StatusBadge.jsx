const COLORS = {
  critical: { bg:"#2a0810", border:"#C0392B", text:"#FF6B6B" },
  high:     { bg:"#1f1400", border:"#D4840A", text:"#FFA94D" },
  medium:   { bg:"#1a1600", border:"#B8A000", text:"#FFD43B" },
  low:      { bg:"#001a12", border:"#00C896", text:"#51CF66" },
  open:     { bg:"#2a0810", border:"#C0392B", text:"#FF6B6B" },
  in_review:{ bg:"#1f1400", border:"#D4840A", text:"#FFA94D" },
  escalated:{ bg:"#1a001f", border:"#9B59B6", text:"#CC5DE8" },
  resolved: { bg:"#001a12", border:"#00C896", text:"#51CF66" },
  waived:   { bg:"#111820", border:"#4a6080", text:"#748fad" },
  open_shift:   { bg:"#001a12", border:"#00C896", text:"#51CF66" },
  closed:   { bg:"#111820", border:"#4a6080", text:"#748fad" },
  reconciled:{ bg:"#001220", border:"#0080ff", text:"#74c0fc" },
  GREEN:    { bg:"#001a12", border:"#00C896", text:"#51CF66" },
  AMBER:    { bg:"#1a1600", border:"#B8A000", text:"#FFD43B" },
  AMBER_HIGH:{ bg:"#1f1400", border:"#D4840A", text:"#FFA94D" },
  RED:      { bg:"#2a0810", border:"#C0392B", text:"#FF6B6B" },
};

export default function StatusBadge({ label, size = "sm" }) {
  const key = (label || "").toLowerCase().replace(/ /g, "_");
  const c = COLORS[key] || COLORS[label] || { bg:"#111820", border:"#4a6080", text:"#748fad" };
  const fs = size === "sm" ? 10 : 12;
  return (
    <span style={{
      display:"inline-block",
      padding: size === "sm" ? "2px 8px" : "3px 10px",
      borderRadius:4,
      fontSize: fs,
      fontWeight:700,
      letterSpacing:"0.08em",
      textTransform:"uppercase",
      background: c.bg,
      border:`1px solid ${c.border}`,
      color: c.text,
      whiteSpace:"nowrap",
    }}>
      {label}
    </span>
  );
}
