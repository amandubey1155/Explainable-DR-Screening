import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { screeningsApi } from "../api/client";
import { DR_CLASSES, getDrClassMeta } from "../utils/drLabels";

export default function HistoryPage() {
  const [records, setRecords] = useState([]);
  const [classFilter, setClassFilter] = useState("");
  const [error, setError] = useState("");

  const loadHistory = async (cls = classFilter) => {
    try {
      const params = cls !== "" ? { predicted_class: Number(cls) } : {};
      const data = await screeningsApi.list(params);
      setRecords(data);
    } catch {
      setError("Failed to load screening history.");
    }
  };

  useEffect(() => {
    loadHistory("");
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Screening History</h1>
          <p className="text-sm text-slate-500">Review previous screenings and download PDF reports</p>
        </div>

        <select
          value={classFilter}
          onChange={(e) => {
            setClassFilter(e.target.value);
            loadHistory(e.target.value);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All DR Categories</option>
          {DR_CLASSES.map((c) => (
            <option key={c.id} value={c.id}>
              {c.short}
            </option>
          ))}
        </select>
      </div>

      {error && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>}

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {records.length === 0 ? (
          <div className="p-6 text-center text-sm text-slate-500">No screening records match this filter.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                <tr>
                  <th className="px-5 py-3">ID</th>
                  <th className="px-5 py-3">Sample Patient</th>
                  <th className="px-5 py-3">Predicted Class</th>
                  <th className="px-5 py-3">Quality</th>
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((r) => {
                  const meta = getDrClassMeta(r.predicted_class);
                  return (
                    <tr key={r.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 font-mono text-xs">#{r.id}</td>
                      <td className="px-5 py-3">
                        <div className="font-semibold">{r.patient_name}</div>
                        <div className="text-xs text-slate-500 font-mono">{r.patient_code}</div>
                      </td>
                      <td className="px-5 py-3">
                        <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${meta.badge}`}>
                          {meta.short} ({(r.confidence_score * 100).toFixed(1)}%)
                        </span>
                      </td>
                      <td className="px-5 py-3 text-xs uppercase text-slate-600">{r.image_quality_status}</td>
                      <td className="px-5 py-3 text-xs text-slate-500">
                        {new Date(r.screened_at).toLocaleString()}
                      </td>
                      <td className="px-5 py-3 text-right space-x-3">
                        <Link to={`/screenings/${r.id}`} className="text-xs font-semibold text-teal-700 hover:underline">
                          View
                        </Link>
                        <button
                          onClick={() => screeningsApi.downloadPdf(r.id, `${r.patient_code}_screening_${r.id}.pdf`)}
                          className="text-xs font-semibold text-slate-700 hover:underline"
                        >
                          PDF
                        </button>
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
