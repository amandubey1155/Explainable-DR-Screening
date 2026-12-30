import { Bar } from "react-chartjs-2";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { screeningsApi } from "../api/client";
import ProtectedImage from "../components/ProtectedImage";
import { DR_CLASSES, getDrClassMeta } from "../utils/drLabels";

export default function ScreeningResultPage() {
  const { id } = useParams();
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    screeningsApi
      .get(id)
      .then(setResult)
      .catch(() => setError("Unable to load screening result."));
  }, [id]);

  const handleDownloadPdf = async () => {
    if (!result) return;
    setDownloading(true);
    try {
      await screeningsApi.downloadPdf(result.id, `${result.patient_code}_screening_${result.id}.pdf`);
    } catch {
      setError("Could not generate PDF report.");
    } finally {
      setDownloading(false);
    }
  };

  if (error) return <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">{error}</div>;
  if (!result) return <div className="p-8 text-center text-sm text-slate-500">Loading screening result...</div>;

  const meta = getDrClassMeta(result.predicted_class);
  const probs = [
    result.prob_class_0,
    result.prob_class_1,
    result.prob_class_2,
    result.prob_class_3,
    result.prob_class_4,
  ];

  const probChartData = {
    labels: DR_CLASSES.map((c) => c.short),
    datasets: [
      {
        label: "Probability (%)",
        data: probs.map((p) => Number((p * 100).toFixed(2))),
        backgroundColor: DR_CLASSES.map((c) => c.color),
        borderRadius: 5,
      },
    ],
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to="/history" className="text-xs font-semibold text-teal-700 hover:underline">
            ← Back to Screening History
          </Link>
          <h1 className="text-2xl font-bold text-slate-900 mt-1">
            Screening Result #{result.id}
          </h1>
        </div>
        <button
          onClick={handleDownloadPdf}
          disabled={downloading}
          className="px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold disabled:opacity-60"
        >
          {downloading ? "Generating PDF..." : "Download PDF Report"}
        </button>
      </div>

      {/* Prominent Disclaimer */}
      <div className="p-4 rounded-xl bg-amber-50 border border-amber-300 text-xs sm:text-sm text-amber-900">
        <strong>Non-Diagnostic Screening Notice:</strong> {result.disclaimer}
      </div>

      {/* Prediction & Patient Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
          <div className="text-xs font-bold text-slate-500 uppercase">Predicted Category</div>
          <div>
            <span className={`inline-block px-3 py-1 rounded-full text-sm font-bold border ${meta.badge}`}>
              Class {result.predicted_class}: {result.predicted_label}
            </span>
          </div>
          <div className="text-sm text-slate-700">
            <strong>Top Probability:</strong> {(result.confidence_score * 100).toFixed(1)}%
          </div>
          <div className="border-t border-slate-200 pt-3 text-xs text-slate-600 space-y-1">
            <div><strong>Sample ID:</strong> {result.patient_code}</div>
            <div><strong>Sample Name:</strong> {result.patient_name}</div>
            <div><strong>Location:</strong> {result.village_or_district}</div>
            <div><strong>Date:</strong> {new Date(result.screened_at).toLocaleString()}</div>
            <div><strong>Image Quality:</strong> {result.image_quality_status.toUpperCase()}</div>
            <div><strong>Model:</strong> {result.model_version_tag}</div>
          </div>
        </div>

        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-bold text-slate-800 mb-3">Class Probability Distribution</h2>
          <div className="h-56">
            <Bar
              data={probChartData}
              options={{
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { x: { min: 0, max: 100 } },
              }}
            />
          </div>
        </div>
      </div>

      {/* Side-by-Side Original + Grad-CAM */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
        <h2 className="text-base font-bold text-slate-900">
          Explainable AI Visual Comparison (Original vs. Grad-CAM)
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="border border-slate-200 rounded-xl p-3 bg-slate-50 text-center">
            <div className="text-xs font-bold text-slate-700 mb-2">Preprocessed Original Image</div>
            <ProtectedImage
              apiUrl={result.original_image_url}
              alt="Preprocessed original retinal fundus"
              className="mx-auto w-64 h-64 object-contain rounded-lg border border-slate-200 bg-black"
            />
          </div>
          <div className="border border-slate-200 rounded-xl p-3 bg-slate-50 text-center">
            <div className="text-xs font-bold text-slate-700 mb-2">Grad-CAM Attention Overlay</div>
            <ProtectedImage
              apiUrl={result.gradcam_image_url}
              alt="Grad-CAM heatmap overlay"
              className="mx-auto w-64 h-64 object-contain rounded-lg border border-slate-200 bg-black"
            />
          </div>
        </div>
        <div className="p-3 rounded-lg bg-slate-100 text-xs text-slate-700">
          <strong>How to read Grad-CAM:</strong> {result.gradcam_explanation}
        </div>
      </div>

      {/* Guidance */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-1">
        <h2 className="text-sm font-bold text-slate-800">Suggested Screening Guidance</h2>
        <p className="text-sm text-slate-700">{result.screening_guidance}</p>
      </div>
    </div>
  );
}
