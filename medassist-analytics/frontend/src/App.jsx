import { useEffect, useState } from "react";
import { Chart as ChartJS, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from "chart.js";
import { Bar } from "react-chartjs-2";
ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend);

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
// Demo only: use your app's real login token instead.
const TOKEN = import.meta.env.VITE_TOKEN || "admin-demo-token";

const iso = (d) => d.toISOString().slice(0, 10);
const daysAgo = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return iso(d); };
const PRESETS = { "All time": null, "Last 7 Days": 7, "Last 30 Days": 30, "Last 3 Months": 90 };

export default function App() {
  const [preset, setPreset] = useState("All time");
  const [range, setRange] = useState({ start: "", end: "" });
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const choose = (name) => {
    setPreset(name);
    const n = PRESETS[name];
    setRange(n ? { start: daysAgo(n), end: iso(new Date()) } : { start: "", end: "" });
  };

  useEffect(() => {
    const params = new URLSearchParams();
    if (range.start) params.set("start_date", range.start);
    if (range.end) params.set("end_date", range.end);
    setLoading(true); setError("");
    fetch(`${API}/analytics/summary?${params}`, { headers: { Authorization: `Bearer ${TOKEN}` } })
      .then(async (r) => {
        if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `Error ${r.status}`);
        return r.json();
      })
      .then(setData)
      .catch((e) => { setData(null); setError(String(e.message)); })
      .finally(() => setLoading(false));
  }, [range]);

  const cards = data && [
    ["Total Users", data.total_users],
    ["Symptom Assessments", data.total_symptom_assessments],
    ["Disease Predictions", data.total_disease_predictions],
    ["Risk Assessments", data.total_risk_assessments],
  ];

  return (
    <div className="wrap">
      <h1>MedAssist AI – Analytics Summary</h1>
      <div className="filters">
        {Object.keys(PRESETS).map((p) => (
          <button key={p} className={preset === p ? "active" : ""} onClick={() => choose(p)}>{p}</button>
        ))}
        <input type="date" value={range.start} onChange={(e) => { setPreset("Custom"); setRange({ ...range, start: e.target.value }); }} />
        <input type="date" value={range.end} onChange={(e) => { setPreset("Custom"); setRange({ ...range, end: e.target.value }); }} />
      </div>
      {loading && <p>Loading…</p>}
      {error && <p className="err">{error}</p>}
      {cards && (
        <>
          <div className="cards">
            {cards.map(([label, value]) => (
              <div className="card" key={label}><h3>{label}</h3><p>{value}</p></div>
            ))}
          </div>
          <div className="chart">
            <Bar
              data={{ labels: cards.map((c) => c[0]), datasets: [{ label: "Records in system", data: cards.map((c) => c[1]), backgroundColor: "#2563eb" }] }}
              options={{ responsive: true, plugins: { legend: { display: false } } }}
            />
          </div>
          <p className="note">Counts reflect records stored in this application only, not disease prevalence. Date filters do not apply to Total Users.</p>
        </>
      )}
    </div>
  );
}
