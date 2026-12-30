export const DR_CLASSES = [
  { id: 0, label: "No Diabetic Retinopathy", short: "0: No DR", badge: "bg-emerald-100 text-emerald-800 border-emerald-200", color: "#10b981" },
  { id: 1, label: "Mild", short: "1: Mild", badge: "bg-lime-100 text-lime-800 border-lime-200", color: "#84cc16" },
  { id: 2, label: "Moderate", short: "2: Moderate", badge: "bg-amber-100 text-amber-800 border-amber-200", color: "#f59e0b" },
  { id: 3, label: "Severe", short: "3: Severe", badge: "bg-orange-100 text-orange-800 border-orange-200", color: "#f97316" },
  { id: 4, label: "Proliferative Diabetic Retinopathy", short: "4: Proliferative", badge: "bg-red-100 text-red-800 border-red-200", color: "#ef4444" },
];

export function getDrClassMeta(classId) {
  return DR_CLASSES.find((c) => c.id === classId) || DR_CLASSES[0];
}
