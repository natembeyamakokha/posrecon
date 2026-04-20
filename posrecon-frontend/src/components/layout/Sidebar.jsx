import { NavLink } from "react-router-dom";

const ACCENT = "#00C896";
const NAV = [
  { to:"/dashboard", label:"Dashboard",      icon:"◈" },
  { to:"/breaks",    label:"Breaks",         icon:"⚠" },
  { to:"/shifts",    label:"Shifts",         icon:"⊟" },
  { to:"/cashiers",  label:"Cashiers",       icon:"◎" },
  { to:"/video",     label:"Video Evidence", icon:"▶" },
  { to:"/reports",   label:"Reports",        icon:"≡" },
];

export default function Sidebar() {
  return (
    <div style={{
      width:220, background:"#080f1e", borderRight:"1px solid #1a2640",
      display:"flex", flexDirection:"column", flexShrink:0,
    }}>
      {/* Logo */}
      <div style={{ padding:"20px 18px", borderBottom:"1px solid #1a2640" }}>
        <div style={{ display:"flex", alignItems:"center", gap:10 }}>
          <div style={{
            width:34, height:34, background:`linear-gradient(135deg,${ACCENT},#008f6a)`,
            borderRadius:8, display:"flex", alignItems:"center", justifyContent:"center",
            fontSize:18, fontWeight:900, color:"#060d1a",
          }}>P</div>
          <div>
            <div style={{ fontSize:15, fontWeight:800, color:"#fff", letterSpacing:"-0.02em" }}>POSRecon</div>
            <div style={{ fontSize:10, color:"#4a6080", letterSpacing:"0.1em", textTransform:"uppercase" }}>Reconciliation</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex:1, padding:"12px 8px" }}>
        {NAV.map(({ to, label, icon }) => (
          <NavLink key={to} to={to} style={({ isActive }) => ({
            display:"flex", alignItems:"center", gap:10,
            padding:"9px 12px", borderRadius:7, marginBottom:2,
            fontSize:13, fontWeight: isActive ? 700 : 500,
            color: isActive ? ACCENT : "#5a7090",
            background: isActive ? "#0d1e30" : "transparent",
            transition:"all 0.15s",
            textDecoration:"none",
          })}>
            <span style={{ fontSize:14, width:18, textAlign:"center" }}>{icon}</span>
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div style={{ padding:"14px 18px", borderTop:"1px solid #1a2640",
                    fontSize:10, color:"#2a3a50", letterSpacing:"0.08em" }}>
        AEGIS Platform Suite · v1.0
      </div>
    </div>
  );
}
