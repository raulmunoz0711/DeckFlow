export function scoreStatus(scores) {
  const values = Object.values(scores ?? {}).filter(v => Number.isFinite(v) && v >= 0 && v <= 100);
  if (!values.length) return { color: "#64748b", label: "Not measured" };
  const lowest = Math.min(...values);
  if (lowest < 40) return { color: "#b91c1c", label: "Low score — review" };
  if (lowest < 75) return { color: "#b45309", label: "Needs review" };
  return { color: "#166534", label: "All measured scores ≥75" };
}
