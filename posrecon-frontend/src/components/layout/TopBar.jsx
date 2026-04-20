import { useState, useEffect } from "react";
import { useLocation } from "react-router-dom";

const TITLES = {
  "/dashboard":"/dashboard → Dashboard",
  "/breaks":   "/breaks → Break Queue",
  "/shifts":   "/shifts → Shift Monitor",
  "/cashiers": "/cashiers → Cashier Activity",
  "/video":    "/video → Video Evidence",
  "/reports":  "/reports → Reports",
};

export default function TopBar() {
  const { pathname } = useLocation();
  const [time, setTime] = useState(new Date());

  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  const eatTime = time.toLocaleTimeString("en-KE", { timeZone:"Africa/Nairobi", hour12:false });

  return (
    <div style={{
      height:52, background:"#080f1e", borderBottom:"1px solid #1a2640",
      display:"flex", alignItems:"center", justifyContent:"space-between",
      padding:"0 24px", flexShrink:0,
    }}>
      <div style={{ fontSize:13, color:"#3a5070", fontFamily:"'IBM Plex Mono',monospace" }}>
        {pathname}
      </div>
      <div style={{ display:"flex", alignItems:"center", gap:20 }}>
        <div style={{ display:"flex", alignItems:"center", gap:6 }}>
          <div style={{ width:7, height:7, borderRadius:"50%", background:"#00C896",
                        boxShadow:"0 0 6px #00C896" }} />
          <span style={{ fontSize:11, color:"#3a5070" }}>API Connected</span>
        </div>
        <div style={{ fontSize:11, color:"#2a3a50", fontFamily:"'IBM Plex Mono',monospace" }}>
          {eatTime} EAT
        </div>
      </div>
    </div>
  );
}
