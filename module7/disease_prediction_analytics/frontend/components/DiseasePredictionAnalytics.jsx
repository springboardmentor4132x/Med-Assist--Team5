import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js'
import { Bar, Doughnut } from 'react-chartjs-2'
import {
  fetchDiseaseDistribution,
  fetchPredictionAnalyticsSummary,
} from '../services/analyticsApi'
import './DiseasePredictionAnalytics.css'

ChartJS.register(
  ArcElement,
  BarElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend
)

const CHART_PALETTE = [
  '#087e8b',
  '#16a6a0',
  '#0ea5e9',
  '#6366f1',
  '#f59e0b',
  '#ec4899',
  '#14b8a6',
  '#8b5cf6',
]

function toUtcDateString(dateObj) {
  return dateObj.toISOString().slice(0, 10)
}

function getPresetRange(presetKey) {
  const now = new Date()
  const end = toUtcDateString(now)
  if (presetKey === '7d') {
    const start = new Date(now)
    start.setUTCDate(start.getUTCDate() - 6)
    return { startDate: toUtcDateString(start), endDate: end }
  }
  if (presetKey === '30d') {
    const start = new Date(now)
    start.setUTCDate(start.getUTCDate() - 29)
    return { startDate: toUtcDateString(start), endDate: end }
  }
  if (presetKey === '3m') {
    const start = new Date(now)
    start.setUTCDate(start.getUTCDate() - 89)
    return { startDate: toUtcDateString(start), endDate: end }
  }
  return { startDate: '', endDate: '' }
}

export default function DiseasePredictionAnalytics({
  token = '',
  apiUrl = 'http://127.0.0.1:8000',
  analyticsClient = null,
}) {
  const [preset, setPreset] = useState('all')
  const [appliedRange, setAppliedRange] = useState({ startDate: '', endDate: '' })
  const [customStart, setCustomStart] = useState('')
  const [customEnd, setCustomEnd] = useState('')

  const [distribution, setDistribution] = useState(null)
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [lastUpdatedAt, setLastUpdatedAt] = useState(null)

  const client = useMemo(
    () =>
      analyticsClient || {
        fetchDiseaseDistribution,
        fetchPredictionAnalyticsSummary,
      },
    [analyticsClient]
  )

  const loadAnalytics = useCallback(
    async (rangeToLoad) => {
      if (!token && !analyticsClient) {
        setDistribution(null)
        setSummary(null)
        setError('Staff authentication token is required to load prediction analytics.')
        return
      }
      if (
        rangeToLoad.startDate &&
        rangeToLoad.endDate &&
        rangeToLoad.startDate > rangeToLoad.endDate
      ) {
        setError('Invalid date range: start date must be on or before end date.')
        return
      }

      setLoading(true)
      setError('')
      try {
        const [distRes, sumRes] = await Promise.all([
          client.fetchDiseaseDistribution({
            token,
            startDate: rangeToLoad.startDate,
            endDate: rangeToLoad.endDate,
            topN: 20,
            apiUrl,
          }),
          client.fetchPredictionAnalyticsSummary({
            token,
            startDate: rangeToLoad.startDate,
            endDate: rangeToLoad.endDate,
            apiUrl,
          }),
        ])
        setDistribution(distRes)
        setSummary(sumRes)
        setLastUpdatedAt(new Date())
      } catch (err) {
        setError(err?.message || 'Unable to load disease prediction analytics.')
      } finally {
        setLoading(false)
      }
    },
    [token, apiUrl, client, analyticsClient]
  )

  useEffect(() => {
    loadAnalytics(appliedRange)
  }, [loadAnalytics, appliedRange])

  const handlePresetClick = (presetKey) => {
    setPreset(presetKey)
    if (presetKey === 'custom') {
      return
    }
    const nextRange = getPresetRange(presetKey)
    setCustomStart(nextRange.startDate)
    setCustomEnd(nextRange.endDate)
    setAppliedRange(nextRange)
  }

  const handleApplyCustomRange = (e) => {
    e.preventDefault()
    if (customStart && customEnd && customStart > customEnd) {
      setError('Invalid date range: start date must be on or before end date.')
      return
    }
    setPreset('custom')
    setAppliedRange({ startDate: customStart, endDate: customEnd })
  }

  const diseaseList = useMemo(
    () =>
      Array.isArray(distribution?.disease_distribution)
        ? distribution.disease_distribution
        : [],
    [distribution]
  )
  const categoryList = useMemo(
    () =>
      Array.isArray(distribution?.category_distribution)
        ? distribution.category_distribution
        : [],
    [distribution]
  )
  const confidenceList = useMemo(
    () =>
      Array.isArray(distribution?.confidence_distribution)
        ? distribution.confidence_distribution
        : [],
    [distribution]
  )

  const barChartData = useMemo(
    () => ({
      labels: diseaseList.map((d) => d.disease_name),
      datasets: [
        {
          label: 'Prediction Records',
          data: diseaseList.map((d) => d.count),
          backgroundColor: diseaseList.map(
            (_, idx) => CHART_PALETTE[idx % CHART_PALETTE.length]
          ),
          borderRadius: 6,
        },
      ],
    }),
    [diseaseList]
  )

  const doughnutChartData = useMemo(() => {
    const useCategories = categoryList.length > 0
    const source = useCategories ? categoryList : diseaseList
    return {
      labels: source.map((item) =>
        useCategories
          ? `${item.category_name} (${item.percentage}%)`
          : `${item.disease_name} (${item.percentage}%)`
      ),
      datasets: [
        {
          data: source.map((item) => item.count),
          backgroundColor: source.map(
            (_, idx) => CHART_PALETTE[idx % CHART_PALETTE.length]
          ),
          borderWidth: 1,
        },
      ],
    }
  }, [categoryList, diseaseList])

  const confidenceChartData = useMemo(
    () => ({
      labels: confidenceList.map((b) => b.range_label),
      datasets: [
        {
          label: 'Predictions in Score Range',
          data: confidenceList.map((b) => b.count),
          backgroundColor: '#0ea5e9',
          borderRadius: 6,
        },
      ],
    }),
    [confidenceList]
  )

  const barOptions = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { precision: 0 },
        },
      },
    }),
    []
  )

  const doughnutOptions = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
        },
      },
    }),
    []
  )

  const totalRecords =
    distribution?.total_predictions ?? summary?.total_predictions ?? 0

  return (
    <section
      className="dpa-section"
      aria-labelledby="disease-prediction-analytics-heading"
    >
      <div className="dpa-header">
        <div>
          <span className="dpa-eyebrow">
            MODULE 7 • MEMBER 2 • DISEASE PREDICTION ANALYTICS
          </span>
          <h2 id="disease-prediction-analytics-heading">
            Disease Prediction Analytics
          </h2>
          <p className="dpa-subtitle">
            Aggregated counts, percentages, and unvalidated model score bands from
            application prediction records.
          </p>
        </div>

        <div className="dpa-header-actions">
          {lastUpdatedAt && (
            <span className="dpa-updated-tag">
              Updated {lastUpdatedAt.toLocaleTimeString()}
            </span>
          )}
          <button
            type="button"
            className="dpa-refresh-btn"
            onClick={() => loadAnalytics(appliedRange)}
            disabled={loading}
          >
            {loading ? 'Refreshing...' : 'Refresh'}
          </button>
        </div>
      </div>

      <div className="dpa-filters-bar" role="group" aria-label="Date range filters">
        <div className="dpa-preset-group">
          <button
            type="button"
            className={`dpa-filter-btn ${preset === 'all' ? 'active' : ''}`}
            onClick={() => handlePresetClick('all')}
            disabled={loading}
          >
            All Time
          </button>
          <button
            type="button"
            className={`dpa-filter-btn ${preset === '7d' ? 'active' : ''}`}
            onClick={() => handlePresetClick('7d')}
            disabled={loading}
          >
            Last 7 Days
          </button>
          <button
            type="button"
            className={`dpa-filter-btn ${preset === '30d' ? 'active' : ''}`}
            onClick={() => handlePresetClick('30d')}
            disabled={loading}
          >
            Last 30 Days
          </button>
          <button
            type="button"
            className={`dpa-filter-btn ${preset === '3m' ? 'active' : ''}`}
            onClick={() => handlePresetClick('3m')}
            disabled={loading}
          >
            Last 3 Months
          </button>
          <button
            type="button"
            className={`dpa-filter-btn ${preset === 'custom' ? 'active' : ''}`}
            onClick={() => handlePresetClick('custom')}
            disabled={loading}
          >
            Custom Range
          </button>
        </div>

        {preset === 'custom' && (
          <form className="dpa-custom-form" onSubmit={handleApplyCustomRange}>
            <label>
              <span>Start Date</span>
              <input
                type="date"
                aria-label="Start Date"
                value={customStart}
                onChange={(e) => setCustomStart(e.target.value)}
              />
            </label>
            <label>
              <span>End Date</span>
              <input
                type="date"
                aria-label="End Date"
                value={customEnd}
                onChange={(e) => setCustomEnd(e.target.value)}
              />
            </label>
            <button type="submit" className="dpa-apply-btn" disabled={loading}>
              Apply Range
            </button>
          </form>
        )}
      </div>

      {loading && (
        <div className="dpa-state-box" role="status">
          <p>Loading disease prediction analytics...</p>
        </div>
      )}

      {!loading && error && (
        <div className="dpa-state-box dpa-error" role="alert">
          <strong>Analytics Error:</strong> {error}
        </div>
      )}

      {!loading && !error && distribution && totalRecords === 0 && (
        <div className="dpa-state-box dpa-empty">
          <h3>No Disease Prediction Records Found</h3>
          <p>
            No persisted prediction records matched the selected date range. Run
            disease predictions or broaden the date filter, then click Refresh.
          </p>
        </div>
      )}

      {!loading && !error && distribution && totalRecords > 0 && (
        <>
          <div className="dpa-kpi-grid">
            <article className="dpa-kpi-card dpa-kpi-primary">
              <span className="dpa-kpi-label">Total Prediction Records</span>
              <strong className="dpa-kpi-value">{totalRecords}</strong>
              <small>UTC inclusive filter applied</small>
            </article>
            <article className="dpa-kpi-card">
              <span className="dpa-kpi-label">Distinct Predicted Diseases</span>
              <strong className="dpa-kpi-value">
                {distribution.distinct_diseases}
              </strong>
              <small>
                {distribution.distinct_categories} category group(s)
              </small>
            </article>
            <article className="dpa-kpi-card">
              <span className="dpa-kpi-label">Most Frequent Output</span>
              <strong className="dpa-kpi-value dpa-kpi-text">
                {summary?.top_predicted_disease ||
                  diseaseList[0]?.disease_name ||
                  'Not available'}
              </strong>
              <small>
                {summary?.top_predicted_disease_count ??
                  diseaseList[0]?.count ??
                  0}{' '}
                record(s) (
                {summary?.top_predicted_disease_percentage ??
                  diseaseList[0]?.percentage ??
                  0}
                %)
              </small>
            </article>
            <article className="dpa-kpi-card">
              <span className="dpa-kpi-label">Average Experimental Score</span>
              <strong className="dpa-kpi-value">
                {summary?.average_model_score_percent !== null &&
                summary?.average_model_score_percent !== undefined
                  ? `${summary.average_model_score_percent}%`
                  : 'Not available'}
              </strong>
              <small>
                {distribution.confidence_scores_available_count} of{' '}
                {totalRecords} record(s) with stored score
              </small>
            </article>
          </div>

          <div className="dpa-charts-grid">
            <article className="dpa-chart-card">
              <h3>Disease-Wise Prediction Counts</h3>
              <div className="dpa-chart-box">
                <Bar data={barChartData} options={barOptions} />
              </div>
            </article>

            <article className="dpa-chart-card">
              <h3>
                {categoryList.length > 0
                  ? 'Prediction Category Share'
                  : 'Disease Share Distribution'}
              </h3>
              <div className="dpa-chart-box">
                <Doughnut data={doughnutChartData} options={doughnutOptions} />
              </div>
            </article>

            {distribution.confidence_scores_available &&
            confidenceList.length > 0 ? (
              <article className="dpa-chart-card dpa-chart-wide">
                <h3>Experimental Model Score Distribution (0–100%)</h3>
                <p className="dpa-chart-note">
                  {distribution.confidence_score_scale}
                </p>
                <div className="dpa-chart-box">
                  <Bar data={confidenceChartData} options={barOptions} />
                </div>
              </article>
            ) : (
              <article className="dpa-chart-card dpa-chart-wide dpa-muted-box">
                <h3>Experimental Model Score Distribution</h3>
                <p>
                  Numerical model confidence scores are not available for the
                  selected prediction records.
                </p>
              </article>
            )}
          </div>

          <div className="dpa-table-wrap">
            <h3>Disease Distribution Breakdown</h3>
            <table className="dpa-table">
              <thead>
                <tr>
                  <th>Predicted Disease Output</th>
                  <th>Count</th>
                  <th>Share (%)</th>
                </tr>
              </thead>
              <tbody>
                {diseaseList.map((row) => (
                  <tr key={row.disease_name}>
                    <td>{row.disease_name}</td>
                    <td>{row.count}</td>
                    <td>{row.percentage}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      <footer className="dpa-disclaimer">
        <strong>Analytics &amp; Medical Scope Notice:</strong>{' '}
        {distribution?.analytics_scope_notice ||
          'Aggregated analytics reflect historical disease prediction records generated by this application only, not confirmed medical diagnoses, population disease prevalence, or clinical certainty.'}
      </footer>
    </section>
  )
}
