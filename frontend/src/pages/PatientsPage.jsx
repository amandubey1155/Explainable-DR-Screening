import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { patientsApi } from "../api/client";
import { getDrClassMeta } from "../utils/drLabels";

const INITIAL_FORM = {
  full_name: "",
  age: 45,
  sex: "unknown",
  village_or_district: "",
  diabetes_duration_years: 5,
  notes: "",
};

export default function PatientsPage() {
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState("");
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [editingId, setEditingId] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState("");

  const loadPatients = async (query = search) => {
    try {
      const data = await patientsApi.list(query);
      setPatients(data);
    } catch {
      setError("Failed to load synthetic patient records.");
    }
  };

  useEffect(() => {
    loadPatients("");
  }, []);

  const handleSelect = async (id) => {
    try {
      const detail = await patientsApi.get(id);
      setSelectedPatient(detail);
    } catch {
      setError("Unable to load patient details.");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const payload = {
        ...form,
        age: Number(form.age),
        diabetes_duration_years: Number(form.diabetes_duration_years),
      };
      if (editingId) {
        await patientsApi.update(editingId, payload);
        if (selectedPatient?.id === editingId) await handleSelect(editingId);
      } else {
        await patientsApi.create(payload);
      }
      setForm(INITIAL_FORM);
      setEditingId(null);
      setShowForm(false);
      await loadPatients();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not save patient record.");
    }
  };

  const startEdit = (patient) => {
    setForm({
      full_name: patient.full_name,
      age: patient.age,
      sex: patient.sex,
      village_or_district: patient.village_or_district,
      diabetes_duration_years: patient.diabetes_duration_years,
      notes: patient.notes || "",
    });
    setEditingId(patient.id);
    setShowForm(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Sample Patients (Synthetic Only)</h1>
          <p className="text-sm text-slate-500">Manage synthetic patient profiles and view screening history</p>
        </div>
        <button
          onClick={() => {
            setForm(INITIAL_FORM);
            setEditingId(null);
            setShowForm((prev) => !prev);
          }}
          className="px-4 py-2 rounded-lg bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold"
        >
          {showForm ? "Cancel" : "+ Add Sample Patient"}
        </button>
      </div>

      {error && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>}

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <h2 className="text-sm font-bold text-slate-800">
            {editingId ? "Edit Sample Patient" : "Add New Synthetic Patient"}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Sample Name *</label>
              <input
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="e.g., Sample Patient 01"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Age (Years) *</label>
              <input
                type="number"
                min={1}
                max={120}
                required
                value={form.age}
                onChange={(e) => setForm({ ...form, age: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Sex</label>
              <select
                value={form.sex}
                onChange={(e) => setForm({ ...form, sex: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="unknown">Unknown</option>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Synthetic Village / District *</label>
              <input
                required
                value={form.village_or_district}
                onChange={(e) => setForm({ ...form, village_or_district: e.target.value })}
                placeholder="e.g., Sample Block A"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Diabetes Duration (Years)</label>
              <input
                type="number"
                min={0}
                max={90}
                value={form.diabetes_duration_years}
                onChange={(e) => setForm({ ...form, diabetes_duration_years: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Notes</label>
              <input
                value={form.notes}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
                placeholder="Optional synthetic notes"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold"
          >
            {editingId ? "Update Record" : "Save Sample Patient"}
          </button>
        </form>
      )}

      {/* Search */}
      <div className="flex gap-2">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && loadPatients(search)}
          placeholder="Search by sample ID (DR-SMP-...), name, or district..."
          className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        />
        <button
          onClick={() => loadPatients(search)}
          className="px-4 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-100 text-sm font-medium"
        >
          Search
        </button>
      </div>

      {/* List + Detail */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-hidden">
          {patients.length === 0 ? (
            <div className="p-6 text-center text-sm text-slate-500">No sample patients found.</div>
          ) : (
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                <tr>
                  <th className="px-4 py-3">Sample ID</th>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Age / Sex</th>
                  <th className="px-4 py-3">Location</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {patients.map((p) => (
                  <tr
                    key={p.id}
                    onClick={() => handleSelect(p.id)}
                    className={`cursor-pointer hover:bg-slate-50 ${
                      selectedPatient?.id === p.id ? "bg-teal-50/60" : ""
                    }`}
                  >
                    <td className="px-4 py-3 font-mono text-xs font-semibold">{p.patient_code}</td>
                    <td className="px-4 py-3 font-medium">{p.full_name}</td>
                    <td className="px-4 py-3 text-slate-600">{p.age} / {p.sex}</td>
                    <td className="px-4 py-3 text-slate-600">{p.village_or_district}</td>
                    <td className="px-4 py-3 text-right space-x-2" onClick={(e) => e.stopPropagation()}>
                      <button onClick={() => startEdit(p)} className="text-xs text-slate-600 hover:underline">
                        Edit
                      </button>
                      <Link
                        to={`/screenings/new?patientId=${p.id}`}
                        className="text-xs font-semibold text-teal-700 hover:underline"
                      >
                        Screen
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5">
          {!selectedPatient ? (
            <div className="text-sm text-slate-500">Click any sample patient row to view details and screening history.</div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-mono text-xs text-teal-700 font-semibold">{selectedPatient.patient_code}</div>
                  <h3 className="text-lg font-bold text-slate-900">{selectedPatient.full_name}</h3>
                  <p className="text-xs text-slate-500">
                    {selectedPatient.age} yrs • {selectedPatient.sex} • {selectedPatient.village_or_district}
                  </p>
                </div>
                <Link
                  to={`/screenings/new?patientId=${selectedPatient.id}`}
                  className="px-3 py-1.5 rounded-lg bg-teal-700 text-white text-xs font-semibold"
                >
                  + Screen
                </Link>
              </div>
              <div className="text-xs text-slate-600">
                <strong>Diabetes duration:</strong> {selectedPatient.diabetes_duration_years} years
                {selectedPatient.notes && <div className="mt-1"><strong>Notes:</strong> {selectedPatient.notes}</div>}
              </div>
              <div className="border-t border-slate-200 pt-3 space-y-2">
                <h4 className="text-xs font-bold text-slate-700 uppercase">Previous Screenings</h4>
                {selectedPatient.screenings.length === 0 ? (
                  <p className="text-xs text-slate-500">No screenings recorded yet.</p>
                ) : (
                  selectedPatient.screenings.map((s) => {
                    const meta = getDrClassMeta(s.predicted_class);
                    return (
                      <Link
                        key={s.id}
                        to={`/screenings/${s.id}`}
                        className="block p-2.5 rounded-lg border border-slate-200 hover:bg-slate-50"
                      >
                        <div className="flex items-center justify-between">
                          <span className={`px-2 py-0.5 rounded-full text-xs font-semibold border ${meta.badge}`}>
                            {meta.short}
                          </span>
                          <span className="text-xs text-slate-500">{(s.confidence_score * 100).toFixed(1)}%</span>
                        </div>
                        <div className="mt-1 text-[11px] text-slate-500">
                          {new Date(s.screened_at).toLocaleString()}
                        </div>
                      </Link>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
