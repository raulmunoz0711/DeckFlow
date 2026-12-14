export const gradeColors = ["#702238","#942735","#b33439","#c65034","#ad6527","#93751b","#767d23","#548134","#328052","#167355"];
export function gradeBand(value) {
  if (!Number.isFinite(value) || value < 0 || value > 10) return null;
  const index = Math.min(9, Math.max(0, Math.ceil(value) - 1));
  return { index, color: gradeColors[index], position: value * 10 };
}
