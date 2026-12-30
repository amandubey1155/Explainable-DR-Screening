import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";
import { useEffect, useState } from "react";
import { Bar, Doughnut } from "react-chartjs-2";
import { Link } from "react-router-dom";
import { authApi, dashboardApi } from "../api/client";
import { DR_CLASSES, getDrClassMeta } from "../utils/drLabels";

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([dashboardApi.summary(), authApi.health()])
      .then(([sumData, healthData]) => {
        setSummary(sumData);
        setHealth(healthData);
      })
      .catch(() => setError("Unable to load dashboard summary. Verify backend & MySQL connection."));
  }, []);

  if (error) {
    return <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">{error}</div>;
  }

  if (!summary) {
    return <div className="p-8 text-center text-sm text-slate-500">Loading dashboard...</div>;
  }

  const chartLabels = summary.class_distribution.map((item) => getDrClassMeta(item.class_id).short);
  const chartCounts = summary.class_distribution.map((item) => item.count);
  const chartColors = DR_CLASSES.map((c) => c.color);

  const chartData = {
    labels: chartLabels,
    datasets: [
      {
        label: "Screenings",
        data: chartCounts,
        backgroundColor: chartColors,
        borderRadius: 6,
      },
    ],
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Screening Dashboard</h1>
          <p className="text-sm text-slate-500">Overview of synthetic patient records and screening activity</p>
        </div>
        <Link
          to="/screenings/new"
          className="px-4 py-2 rounded-lg bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold transition"
        >
          + New Retinal Screening
        </Link>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <div className="text-xs font-semibold text-slate-500 uppercase">Sample Patients</div>
          <div className="mt-2 text-3xl font-bold text-slate-900">{summary.total_patients}</div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <div className="text-xs font-semibold text-slate-500 uppercase">Total Screenings</div>
          <div className="mt-2 text-3xl font-bold text-slate-900">{summary.total_screenings}</div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <div className="text-xs font-semibold text-slate-500 uppercase">AI Model Weights</div>
          <div className="mt-2 flex items-center gap-2">
            <span
              className={`inline-block h-3 w-3 rounded-full ${
                health?.model_weights_present ? "bg-emerald-500" : "bg-amber-500"
              }`}
            />
            <span className="text-sm font-semibold text-slate-800">
              {health?.model_weights_present ? "Loaded & Ready" : "Not Placed Yet (.keras missing)"}
            </span>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-4">Predicted DR Category Counts</h2>
          <div className="h-64">
            <Bar
              data={chartData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
              }}
            />
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-4">Screening Category Share</h2>
          <div className="h-64 flex items-center justify-center">
            <Doughnut
              data={chartData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: "right" } },
              }}
            />
          </div>
        </div>
      </div>

      {/* Recent Screenings */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-800">Recent Screenings</h2>
          <Link to="/history" className="text-xs font-semibold text-teal-700 hover:underline">
            View All History →
          </Link>
        </div>

        {summary.recent_screenings.length === 0 ? (
          <div className="p-6 text-center text-sm text-slate-500">
            No screenings recorded yet. Add a sample patient and upload a retinal image to begin.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                <tr>
                  <th className="px-5 py-3">Sample ID</th>
                  <th className="px-5 py-3">Sample Name</th>
                  <th className="px-5 py-3">Predicted Category</th>
                  <th className="px-5 py-3">Top Prob.</th>
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {summary.recent_screenings.map((row) => {
                  const meta = getDrClassMeta(row.predicted_class);
                  return (
                    <tr key={row.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 font-mono text-xs font-semibold">{row.patient_code}</td>
                      <td className="px-5 py-3">{row.patient_name}</td>
                      <td className="px-5 py-3">
                        <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${meta.badge}`}>
                          {meta.short}
                        </span>
                      </td>
                      <td className="px-5 py-3">{(row.confidence_score * 100).toFixed(1)}%</td>
                      <td className="px-5 py-3 text-xs text-slate-500">
                        {new Date(row.screened_at).toLocaleString()}
                      </td>
                      <td className="px-5 py-3 text-right">
                        <Link
                          to={`/screenings/${row.id}`}
                          className="text-xs font-semibold text-teal-700 hover:underline"
                        >
                          View Result
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
