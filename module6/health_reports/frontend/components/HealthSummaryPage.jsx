import { useCallback, useEffect, useState } from 'react'
import {
  downloadHealthReportPdf,
  generateHealthReport,
  getHealthReportDetail,
  getHealthReportsHistory,
  getHealthSummary,
} from '../../../../frontend/src/services/api'
import './HealthSummaryPage.css'

const formatDateTime = (isoValue) => {
  if (!isoValue) return 'Not available'
  const date = new Date(isoValue)
  if (Number.isNaN(date.getTime())) return String(isoValue)
  return date.toLocaleString()
}

export default function HealthSummaryPage({ token, refreshTrigger = 0 }) {
  const [summary, setSummary] = useState(null)
  const [history, setHistory] = useState(null)
  const [page, setPage] = useState(1)
  const pageSize = 5

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionMessage, setActionMessage] = useState('')

  const [selectedDetail, setSelectedDetail] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [busyAssessmentId, setBusyAssessmentId] = useState(null)
  const [downloadingReportId, setDownloadingReportId] = useState(null)

  const loadSummaryAndHistory = useCallback(
    async (targetPage = page) => {
      if (!token) return
      setLoading(true)
      setError('')
      try {
        const [summaryData, historyData] = await Promise.all([
          getHealthSummary(token),
          getHealthReportsHistory(token, targetPage, pageSize),
        ])
        setSummary(summaryData)
        setHistory(historyData)
      } catch (err) {
        setError(err.message || 'Unable to load patient health summary and history.')
      } finally {
        setLoading(false)
      }
    },
    [token, page]
  )

  useEffect(() => {
    loadSummaryAndHistory(page)
  }, [loadSummaryAndHistory, page, refreshTrigger])

  const handleViewDetails = async (reportId) => {
    if (!reportId) return
    setDetailLoading(true)
    setError('')
    try {
      const detail = await getHealthReportDetail(reportId, token)
      setSelectedDetail(detail)
    } catch (err) {
      setError(err.message || 'Unable to load report details.')
    } finally {
      setDetailLoading(false)
    }
  }

  const handleGenerateReport = async (assessmentId) => {
    if (!assessmentId) return
    setBusyAssessmentId(assessmentId)
    setError('')
    setActionMessage('')
    try {
      const generated = await generateHealthReport({ assessment_id: assessmentId }, token)
      setSelectedDetail(generated)
      setActionMessage(`Health report #${generated.report_id} ready for assessment #${assessmentId}.`)
      await loadSummaryAndHistory(page)
    } catch (err) {
      setError(err.message || 'Unable to generate health report.')
    } finally {
      setBusyAssessmentId(null)
    }
  }

  const handleDownloadPdf = async (reportId) => {
    if (!reportId) return
    setDownloadingReportId(reportId)
    setError('')
    try {
      await downloadHealthReportPdf(reportId, token)
    } catch (err) {
      setError(err.message || 'Unable to download PDF report.')
    } finally {
      setDownloadingReportId(null)
    }
  }

  const profile = summary?.patient_profile
  const latest = summary?.latest_assessment
  const latestUnreported = summary?.latest_unreported_assessment
  const historyItems = history?.items || []

  return (
    <main className="main-content health-summary-page">
      <section className="welcome-section">
        <div>
          <p className="eyebrow">MODULE 6 • PATIENT HEALTH SUMMARY &amp; HISTORY</p>
          <h1>
            Health Summary <span>&amp; Reports.</span>
          </h1>
          <p className="welcome-description">
            Review your stored profile details, recorded symptom assessments,
            integrated module outputs, and downloadable PDF health reports.
          </p>
        </div>

        <div className="welcome-icon" aria-hidden="true">
          📋
        </div>
      </section>

      {error && (
        <div className="hs-alert hs-alert-error" role="alert">
          <div>
            <strong>Error:</strong> {error}
          </div>
          <button
            type="button"
            className="hs-retry-btn"
            onClick={() => loadSummaryAndHistory(page)}
          >
            Retry
          </button>
        </div>
      )}

      {actionMessage && (
        <div className="hs-alert hs-alert-info" role="status">
          <span>{actionMessage}</span>
          <button
            type="button"
            className="hs-close-inline"
            onClick={() => setActionMessage('')}
            aria-label="Dismiss"
          >
            ×
          </button>
        </div>
      )}

      {loading ? (
        <div className="hs-loading-card" role="status">
          <div className="hs-spinner" aria-hidden="true" />
          <p>Loading your health summary and assessment history...</p>
        </div>
      ) : (
        <>
          {/* Summary KPI Grid */}
          <section className="hs-kpi-grid" aria-label="Health Summary Overview">
            <article className="hs-kpi-card">
              <span className="hs-kpi-label">Total Assessments</span>
              <strong className="hs-kpi-value">
                {summary?.total_assessments ?? 0}
              </strong>
              <span className="hs-kpi-hint">Recorded symptom submissions</span>
            </article>

            <article className="hs-kpi-card">
              <span className="hs-kpi-label">Generated Reports</span>
              <strong className="hs-kpi-value">
                {summary?.total_generated_reports ?? 0}
              </strong>
              <span className="hs-kpi-hint">PDF-ready health reports</span>
            </article>

            <article className="hs-kpi-card">
              <span className="hs-kpi-label">Latest Assessment Date</span>
              <strong className="hs-kpi-date">
                {formatDateTime(summary?.latest_assessment_date)}
              </strong>
              <span className="hs-kpi-hint">Most recent submission</span>
            </article>

            <article className="hs-kpi-card">
              <span className="hs-kpi-label">Latest Status</span>
              <strong className="hs-kpi-status">
                {summary?.latest_status || 'Not available'}
              </strong>
              <span className="hs-kpi-hint">Based on recorded outputs</span>
            </article>
          </section>

          {/* Patient Information */}
          <section className="hs-panel">
            <div className="hs-panel-header">
              <h2>Patient Information</h2>
              <span className="hs-badge">Patient ID #{profile?.user_id ?? '---'}</span>
            </div>
            <div className="hs-info-grid">
              <div>
                <span>Full Name</span>
                <strong>{profile?.full_name || 'Not available'}</strong>
              </div>
              <div>
                <span>Email</span>
                <strong>{profile?.email || 'Not available'}</strong>
              </div>
              <div>
                <span>Age</span>
                <strong>
                  {profile?.age !== null && profile?.age !== undefined
                    ? `${profile.age} years`
                    : 'Not available'}
                </strong>
              </div>
              <div>
                <span>Gender</span>
                <strong>{profile?.gender || 'Not available'}</strong>
              </div>
              <div>
                <span>Blood Group</span>
                <strong>{profile?.blood_group || 'Not available'}</strong>
              </div>
              <div>
                <span>Contact Number</span>
                <strong>{profile?.contact_number || 'Not available'}</strong>
              </div>
            </div>
          </section>

          {/* Empty State or Latest Assessment Snapshot */}
          {summary?.total_assessments === 0 ? (
            <section className="hs-empty-card">
              <h2>No Recorded Assessments Yet</h2>
              <p>
                You have not submitted any symptom assessments yet. Complete an
                assessment in the Assessment &amp; Records tab to generate your
                health summary, historical timeline, and PDF reports.
              </p>
            </section>
          ) : (
            <section className="hs-panel">
              <div className="hs-panel-header">
                <div>
                  <span className="hs-eyebrow">LATEST RECORDED ASSESSMENT</span>
                  <h2>
                    Assessment #{latest?.assessment_id ?? latestUnreported?.assessment_id}
                  </h2>
                </div>
                {latest?.report_id ? (
                  <div className="hs-header-actions">
                    <button
                      type="button"
                      className="hs-btn hs-btn-secondary"
                      onClick={() => handleViewDetails(latest.report_id)}
                    >
                      View Details
                    </button>
                    <button
                      type="button"
                      className="hs-btn hs-btn-primary"
                      onClick={() => handleDownloadPdf(latest.report_id)}
                      disabled={downloadingReportId === latest.report_id}
                    >
                      {downloadingReportId === latest.report_id
                        ? 'Preparing PDF...'
                        : 'Download PDF'}
                    </button>
                  </div>
                ) : (
                  latestUnreported && (
                    <button
                      type="button"
                      className="hs-btn hs-btn-primary"
                      onClick={() => handleGenerateReport(latestUnreported.assessment_id)}
                      disabled={busyAssessmentId === latestUnreported.assessment_id}
                    >
                      {busyAssessmentId === latestUnreported.assessment_id
                        ? 'Generating...'
                        : 'Generate Health Report'}
                    </button>
                  )
                )}
              </div>

              <div className="hs-latest-grid">
                <div className="hs-subcard">
                  <h3>Submitted Symptoms</h3>
                  <div className="hs-chip-list">
                    {(
                      latest?.submitted_symptoms ||
                      latestUnreported?.submitted_symptoms ||
                      []
                    ).map((sym) => (
                      <span key={sym} className="hs-chip">
                        {sym}
                      </span>
                    ))}
                  </div>
                  <p className="hs-submeta">
                    Duration:{' '}
                    {(latest?.duration_days ?? latestUnreported?.duration_days ?? 'Not available')}{' '}
                    day(s) • Blood Pressure: {latest?.blood_pressure || 'Not available'} •
                    Cholesterol: {latest?.cholesterol_level || 'Not available'}
                  </p>
                </div>

                <div className="hs-subcard">
                  <h3>Disease Prediction (Module 3)</h3>
                  {latest?.disease_prediction?.available ? (
                    <>
                      <p>
                        <strong>Primary Output:</strong>{' '}
                        {latest.disease_prediction.primary_prediction}
                      </p>
                      <p className="hs-submeta">
                        Tier: {latest.disease_prediction.confidence_tier} (not a
                        confirmed clinical probability)
                      </p>
                    </>
                  ) : (
                    <p className="hs-muted">
                      {latestUnreported?.disease_prediction_summary || 'Not available'}
                    </p>
                  )}
                </div>

                <div className="hs-subcard">
                  <h3>Risk &amp; Emergency Assessment (Module 4)</h3>
                  {latest?.risk_assessment?.available ? (
                    <>
                      <p>
                        <strong>Severity:</strong>{' '}
                        {latest.risk_assessment.severity_level} |{' '}
                        <strong>Risk Category:</strong>{' '}
                        {latest.risk_assessment.risk_category}
                      </p>
                      <p className="hs-submeta">
                        Risk Score:{' '}
                        {latest.risk_assessment.risk_score ?? 'Not available'} •
                        Emergency:{' '}
                        {latest.risk_assessment.emergency_detected === true
                          ? `Detected (${latest.risk_assessment.emergency_level})`
                          : latest.risk_assessment.emergency_detected === false
                            ? 'None matched'
                            : 'Not available'}
                      </p>
                    </>
                  ) : (
                    <p className="hs-muted">
                      {latestUnreported?.risk_category_summary || 'Not available'}
                    </p>
                  )}
                </div>

                <div className="hs-subcard">
                  <h3>Recommendations (Module 5)</h3>
                  {latest?.recommendations?.available &&
                  latest.recommendations.suggestions.length > 0 ? (
                    <ul className="hs-rec-mini-list">
                      {latest.recommendations.suggestions.slice(0, 3).map((rec, idx) => (
                        <li key={rec.recommendation_id || idx}>
                          {rec.recommendation_text}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="hs-muted">
                      {latestUnreported?.recommendation_summary || 'Not available'}
                    </p>
                  )}
                  {(latest?.recommendations?.healthcare_recommendations?.available ||
                    latest?.recommendations?.follow_up_guidance?.available) && (
                    <p className="hs-submeta">
                      {latest.recommendations.healthcare_recommendations?.available &&
                        `Healthcare Care: ${latest.recommendations.healthcare_recommendations.general_care_guidance?.length || 0} note(s)`}
                      {latest.recommendations.healthcare_recommendations?.available &&
                        latest.recommendations.follow_up_guidance?.available &&
                        ' • '}
                      {latest.recommendations.follow_up_guidance?.available &&
                        `Follow-up: ${latest.recommendations.follow_up_guidance.follow_up_interval}`}
                    </p>
                  )}
                </div>
              </div>
            </section>
          )}

          {/* Selected Historical Report Detail Panel */}
          {(detailLoading || selectedDetail) && (
            <section className="hs-panel hs-detail-panel" aria-live="polite">
              <div className="hs-panel-header">
                <div>
                  <span className="hs-eyebrow">HISTORICAL REPORT DETAILS</span>
                  <h2>
                    {detailLoading
                      ? 'Loading report details...'
                      : `Health Report #${selectedDetail.report_id} (Assessment #${selectedDetail.assessment_id})`}
                  </h2>
                </div>
                <div className="hs-header-actions">
                  {selectedDetail && (
                    <button
                      type="button"
                      className="hs-btn hs-btn-primary"
                      onClick={() => handleDownloadPdf(selectedDetail.report_id)}
                      disabled={downloadingReportId === selectedDetail.report_id}
                    >
                      {downloadingReportId === selectedDetail.report_id
                        ? 'Preparing PDF...'
                        : 'Download PDF'}
                    </button>
                  )}
                  <button
                    type="button"
                    className="hs-btn hs-btn-secondary"
                    onClick={() => setSelectedDetail(null)}
                  >
                    Close
                  </button>
                </div>
              </div>

              {selectedDetail && !detailLoading && (
                <div className="hs-detail-body">
                  <div className="hs-info-grid">
                    <div>
                      <span>Assessment Date</span>
                      <strong>{formatDateTime(selectedDetail.assessment_date)}</strong>
                    </div>
                    <div>
                      <span>Report Generated</span>
                      <strong>{formatDateTime(selectedDetail.report_date)}</strong>
                    </div>
                    <div>
                      <span>Blood Pressure</span>
                      <strong>{selectedDetail.blood_pressure}</strong>
                    </div>
                    <div>
                      <span>Cholesterol</span>
                      <strong>{selectedDetail.cholesterol_level}</strong>
                    </div>
                    <div>
                      <span>Duration</span>
                      <strong>{selectedDetail.duration_days} day(s)</strong>
                    </div>
                    <div>
                      <span>Additional Notes</span>
                      <strong>{selectedDetail.additional_notes}</strong>
                    </div>
                  </div>

                  <div className="hs-detail-block">
                    <h3>Submitted Symptoms</h3>
                    <div className="hs-chip-list">
                      {selectedDetail.submitted_symptoms.map((sym) => (
                        <span key={sym} className="hs-chip">
                          {sym}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="hs-detail-block">
                    <h3>Module 3 — Disease Prediction</h3>
                    {selectedDetail.disease_prediction.available ? (
                      <>
                        <p>
                          <strong>Primary Output:</strong>{' '}
                          {selectedDetail.disease_prediction.primary_prediction} (
                          {selectedDetail.disease_prediction.confidence_tier})
                        </p>
                        {selectedDetail.disease_prediction.top_predictions.length > 0 && (
                          <ul className="hs-detail-list">
                            {selectedDetail.disease_prediction.top_predictions.map(
                              (match, idx) => (
                                <li key={`${match.disease}-${idx}`}>
                                  <strong>
                                    {idx + 1}. {match.disease}
                                  </strong>{' '}
                                  — Model score:{' '}
                                  {match.probability_percent || 'Not available'}
                                  {match.clinical_reason
                                    ? ` (${match.clinical_reason})`
                                    : ''}
                                </li>
                              )
                            )}
                          </ul>
                        )}
                      </>
                    ) : (
                      <p className="hs-muted">Not available</p>
                    )}
                  </div>

                  <div className="hs-detail-block">
                    <h3>Module 4 — Risk &amp; Emergency Assessment</h3>
                    {selectedDetail.risk_assessment.available ? (
                      <p>
                        <strong>Severity:</strong>{' '}
                        {selectedDetail.risk_assessment.severity_level} |{' '}
                        <strong>Risk Category:</strong>{' '}
                        {selectedDetail.risk_assessment.risk_category} |{' '}
                        <strong>Risk Score:</strong>{' '}
                        {selectedDetail.risk_assessment.risk_score ?? 'Not available'} |{' '}
                        <strong>Emergency:</strong>{' '}
                        {selectedDetail.risk_assessment.emergency_detected === true
                          ? `Yes (${selectedDetail.risk_assessment.emergency_level})`
                          : selectedDetail.risk_assessment.emergency_detected === false
                            ? 'No'
                            : 'Not available'}
                      </p>
                    ) : (
                      <p className="hs-muted">Not available</p>
                    )}
                  </div>

                  <div className="hs-detail-block">
                    <h3>Module 5 — Healthcare &amp; Preventive Recommendations</h3>
                    {selectedDetail.recommendations.available &&
                    selectedDetail.recommendations.suggestions.length > 0 ? (
                      <ul className="hs-detail-list">
                        {selectedDetail.recommendations.suggestions.map((rec, idx) => (
                          <li key={rec.recommendation_id || idx}>
                            <strong>[{rec.condition_name}]</strong>{' '}
                            {rec.recommendation_text} <em>(Source: {rec.source})</em>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="hs-muted">
                        {selectedDetail.recommendations.status_message || 'Not available'}
                      </p>
                    )}
                    {selectedDetail.recommendations.lifestyle_advice?.available && (
                      <div className="hs-lifestyle-summary" style={{ marginTop: '10px' }}>
                        <p>
                          <strong>Lifestyle Advice (Activity Mode:</strong>{' '}
                          {selectedDetail.recommendations.lifestyle_advice.activity_mode}
                          {selectedDetail.recommendations.lifestyle_advice.high_caution
                            ? ' • High Caution'
                            : ''}
                          <strong>):</strong>{' '}
                          {selectedDetail.recommendations.lifestyle_advice.safety_notice}
                        </p>
                      </div>
                    )}
                    {selectedDetail.recommendations.healthcare_recommendations?.available && (
                      <div className="hs-healthcare-rec-summary" style={{ marginTop: '10px' }}>
                        <p>
                          <strong>Healthcare Recommendations (</strong>
                          {selectedDetail.recommendations.healthcare_recommendations.clinical_specification_status}
                          <strong>):</strong>{' '}
                          {(selectedDetail.recommendations.healthcare_recommendations.general_care_guidance || [])
                            .map((item) => item.title)
                            .join('; ') || 'General educational care context recorded'}
                        </p>
                      </div>
                    )}
                    {selectedDetail.recommendations.follow_up_guidance?.available && (
                      <div className="hs-followup-summary" style={{ marginTop: '10px' }}>
                        <p>
                          <strong>Follow-up Guidance (Interval:</strong>{' '}
                          {selectedDetail.recommendations.follow_up_guidance.follow_up_interval}
                          {' • '}
                          <strong>Urgency:</strong>{' '}
                          {selectedDetail.recommendations.follow_up_guidance.urgency_classification}
                          <strong>):</strong>{' '}
                          {(selectedDetail.recommendations.follow_up_guidance.guidance_points || [])
                            .map((pt) => pt.title)
                            .join('; ') || 'General follow-up reminders recorded'}
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </section>
          )}

          {/* Assessment History Section */}
          <section className="hs-panel">
            <div className="hs-panel-header">
              <div>
                <h2>Assessment History</h2>
                <p className="hs-subtitle">
                  Latest assessments shown first. Historical assessments are preserved
                  when new assessments are created.
                </p>
              </div>
              <span className="hs-badge">
                Total: {history?.total_assessments ?? 0}
              </span>
            </div>

            {historyItems.length === 0 ? (
              <p className="hs-muted">No saved assessments found.</p>
            ) : (
              <>
                <div className="hs-history-list">
                  {historyItems.map((item) => (
                    <article key={item.assessment_id} className="hs-history-card">
                      <div className="hs-history-top">
                        <div>
                          <strong>
                            {item.report_id
                              ? `Report #${item.report_id} • Assessment #${item.assessment_id}`
                              : `Assessment #${item.assessment_id}`}
                          </strong>
                          <span className="hs-history-date">
                            {formatDateTime(item.assessment_date)}
                          </span>
                        </div>
                        <div className="hs-history-actions">
                          {item.has_generated_report && item.report_id ? (
                            <>
                              <button
                                type="button"
                                className="hs-btn hs-btn-secondary"
                                onClick={() => handleViewDetails(item.report_id)}
                              >
                                View Details
                              </button>
                              <button
                                type="button"
                                className="hs-btn hs-btn-primary"
                                onClick={() => handleDownloadPdf(item.report_id)}
                                disabled={downloadingReportId === item.report_id}
                              >
                                {downloadingReportId === item.report_id
                                  ? 'Preparing...'
                                  : 'Download PDF'}
                              </button>
                            </>
                          ) : (
                            <button
                              type="button"
                              className="hs-btn hs-btn-primary"
                              onClick={() => handleGenerateReport(item.assessment_id)}
                              disabled={busyAssessmentId === item.assessment_id}
                            >
                              {busyAssessmentId === item.assessment_id
                                ? 'Generating...'
                                : 'Generate Report'}
                            </button>
                          )}
                        </div>
                      </div>

                      <div className="hs-history-grid">
                        <div>
                          <span>Submitted Symptoms</span>
                          <strong>
                            {item.submitted_symptoms.length > 0
                              ? item.submitted_symptoms.join(', ')
                              : 'Not available'}
                          </strong>
                        </div>
                        <div>
                          <span>Disease Prediction</span>
                          <strong>{item.disease_prediction_summary}</strong>
                        </div>
                        <div>
                          <span>Risk / Severity</span>
                          <strong>{item.risk_category_summary}</strong>
                        </div>
                        <div>
                          <span>Recommendations</span>
                          <strong>{item.recommendation_summary}</strong>
                        </div>
                      </div>
                    </article>
                  ))}
                </div>

                {history && history.total_pages > 1 && (
                  <div className="hs-pagination">
                    <button
                      type="button"
                      className="hs-btn hs-btn-secondary"
                      disabled={page <= 1}
                      onClick={() => setPage((p) => Math.max(1, p - 1))}
                    >
                      ← Previous
                    </button>
                    <span>
                      Page {history.page} of {history.total_pages}
                    </span>
                    <button
                      type="button"
                      className="hs-btn hs-btn-secondary"
                      disabled={page >= history.total_pages}
                      onClick={() =>
                        setPage((p) => Math.min(history.total_pages, p + 1))
                      }
                    >
                      Next →
                    </button>
                  </div>
                )}
              </>
            )}
          </section>

          <p className="hs-medical-disclaimer">
            <strong>Medical Disclaimer:</strong>{' '}
            {summary?.medical_disclaimer ||
              'MedAssist AI provides preliminary health information for decision support only. AI-generated predictions and recommendations are not confirmed medical diagnoses and do not replace professional medical advice.'}
          </p>
        </>
      )}
    </main>
  )
}
