import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from "recharts";

const COLORS = { critical:"#C0392B", high:"#D4840A", medium:"#B8A000", low:"#00C896" };

export default function BreakSeverityPie({ data = {} }) {
  const chartData = Object.entries(data)
    .filter(([,v]) => v > 0)
    .map(([name, value]) => ({ name, value }));

  if (!chartData.length) return (
    <div style={{ textAlign:"center", padding:30, color:"#2a3a50", fontSize:13 }}>
      No breaks to display.
    </div>
  );

  return (
    <ResponsiveContainer width="100%" height={160}>
      <PieChart>
        <Pie data={chartData} cx="50%" cy="50%" innerRadius={40} outerRadius={70}
             paddingAngle={3} dataKey="value">
          {chartData.map(({ name }) => (
            <Cell key={name} fill={COLORS[name] || "#4a6080"} />
          ))}
        </Pie>
        <Tooltip
          contentStyle={{ background:"#0a1424", border:"1px solid #1a2640",
                          borderRadius:6, fontSize:12, color:"#c0d0e8" }}
          formatter={(v, n) => [v, n.charAt(0).toUpperCase()+n.slice(1)]}
        />
      </PieChart>
    </ResponsiveContainer>
  );
}
