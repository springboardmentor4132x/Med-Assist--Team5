const DEFAULT_API_URL = 'http://127.0.0.1:8000'

export const formatAnalyticsError = (detail) => {
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg || 'Invalid request').join(' ')
  }
  return 'Unable to load disease prediction analytics.'
}

function buildQueryParams({ startDate, endDate, topN }) {
  const params = new URLSearchParams()
  if (startDate) {
    params.set('start_date', startDate)
  }
  if (endDate) {
    params.set('end_date', endDate)
  }
  if (typeof topN === 'number' && topN > 0) {
    params.set('top_n', String(topN))
  }
  const qs = params.toString()
  return qs ? `?${qs}` : ''
}

export async function fetchDiseaseDistribution({
  token,
  startDate = '',
  endDate = '',
  topN = 20,
  apiUrl = DEFAULT_API_URL,
}) {
  const query = buildQueryParams({ startDate, endDate, topN })
  const response = await fetch(`${apiUrl}/analytics/disease-distribution${query}`, {
    method: 'GET',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(formatAnalyticsError(data.detail))
  }
  return data
}

export async function fetchPredictionAnalyticsSummary({
  token,
  startDate = '',
  endDate = '',
  apiUrl = DEFAULT_API_URL,
}) {
  const query = buildQueryParams({ startDate, endDate })
  const response = await fetch(`${apiUrl}/analytics/summary${query}`, {
    method: 'GET',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(formatAnalyticsError(data.detail))
  }
  return data
}
