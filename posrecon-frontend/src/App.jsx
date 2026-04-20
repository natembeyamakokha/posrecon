import { Routes, Route, Navigate } from "react-router-dom";
import Sidebar from "./components/layout/Sidebar.jsx";
import TopBar from "./components/layout/TopBar.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Breaks from "./pages/Breaks.jsx";
import Shifts from "./pages/Shifts.jsx";
import Cashiers from "./pages/Cashiers.jsx";
import VideoEvidence from "./pages/VideoEvidence.jsx";
import Reports from "./pages/Reports.jsx";

const G = {
  app: { display:"flex", minHeight:"100vh", background:"#060d1a",
         fontFamily:"'IBM Plex Sans','Segoe UI',sans-serif", color:"#c0d0e8" },
  main: { flex:1, display:"flex", flexDirection:"column", minWidth:0 },
  content: { flex:1, padding:"24px 28px", overflowY:"auto" },
};

export default function App() {
  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&family=IBM+Plex+Sans:wght@400;500;600;700;800&display=swap');
        *{box-sizing:border-box}
        ::-webkit-scrollbar{width:5px}
        ::-webkit-scrollbar-track{background:#0a1020}
        ::-webkit-scrollbar-thumb{background:#1e2d4a;border-radius:3px}
        select option{background:#0d1424}
        a{color:inherit;text-decoration:none}
      `}</style>
      <div style={G.app}>
        <Sidebar />
        <div style={G.main}>
          <TopBar />
          <div style={G.content}>
            <Routes>
              <Route path="/" element={<Navigate to="/dashboard" />} />
              <Route path="/dashboard"  element={<Dashboard />} />
              <Route path="/breaks"     element={<Breaks />} />
              <Route path="/shifts"     element={<Shifts />} />
              <Route path="/cashiers"   element={<Cashiers />} />
              <Route path="/video"      element={<VideoEvidence />} />
              <Route path="/reports"    element={<Reports />} />
            </Routes>
          </div>
        </div>
      </div>
    </>
  );
}
