export function getAnalysisAverageScore(analysis) {
  if (analysis?.evaluation?.overall_score != null) {
    return Number(analysis.evaluation.overall_score)
  }
  const results = Array.isArray(analysis?.matched_results)
    ? analysis.matched_results
    : []
  if (results.length === 0) return null
  const topSlice = results.slice(0, 10)
  const avg =
    topSlice.reduce((sum, r) => sum + Number(r?.overall_score ?? 0), 0) /
    topSlice.length
  return Math.round(avg * 10) / 10
}
