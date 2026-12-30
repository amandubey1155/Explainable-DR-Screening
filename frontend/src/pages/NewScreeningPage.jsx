import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { patientsApi, screeningsApi } from "../api/client";

export default function NewScreeningPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [patients, setPatients] = useState([]);
  const [patientId, setPatientId] = useState(searchParams.get("patientId") || "");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    patientsApi
      .list()
      .then((data) => {
        setPatients(data);
        if (!patientId && data.length > 0) setPatientId(String(data[0].id));
      })
      .catch(() => setError("Unable to load patients."));
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    setError("");
    if (!selected) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!patientId || !file) {
      setError("Please select a sample patient and a retinal fundus image.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const result = await screeningsApi.create(patientId, file);
      navigate(`/screenings/${result.id}`);
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (typeof detail === "object" && detail?.quality_report) {
        setError(`${detail.message} (${detail.quality_report.reasons.join(" ")})`);
      } else {
        setError(detail || "Screening failed. Check image quality and model availability.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">New Retinal Screening</h1>
        <p className="text-sm text-slate-500">
          Upload a retinal fundus image (.jpg, .jpeg, .png up to 10 MB) for AI screening &amp; Grad-CAM analysis
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Select Sample Patient *
          </label>
          <select
            required
            value={patientId}
            onChange={(e) => setPatientId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {patients.length === 0 && <option value="">No sample patients found—create one first</option>}
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.patient_code} — {p.full_name} ({p.village_or_district})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Retinal Fundus Image *
          </label>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,image/jpeg,image/png"
            onChange={handleFileChange}
            className="block w-full text-sm text-slate-600 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-teal-50 file:text-teal-700 hover:file:bg-teal-100"
          />
        </div>

        {previewUrl && (
          <div className="border border-slate-200 rounded-xl p-4 bg-slate-50 text-center">
            <div className="text-xs font-semibold text-slate-600 mb-2">Uploaded Image Preview</div>
            <img
              src={previewUrl}
              alt="Retinal preview"
              className="mx-auto max-h-64 rounded-lg border border-slate-200 object-contain"
            />
          </div>
        )}

        <button
          type="submit"
          disabled={loading || patients.length === 0}
          className="w-full py-3 rounded-lg bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold disabled:opacity-60 transition"
        >
          {loading ? "Running Quality Checks, AI Prediction & Grad-CAM..." : "Analyze Retinal Image"}
        </button>
      </form>
    </div>
  );
}
