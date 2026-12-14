import { useCallback, useEffect, useState } from 'react'
import FollowUpGuidance from '../components/recommendations/FollowUpGuidance'
import HealthcareRecommendations from '../components/recommendations/HealthcareRecommendations'
import LifestyleAdvice from '../components/recommendations/LifestyleAdvice'
import PreventiveCare from '../components/recommendations/PreventiveCare'
import {
  generateTreatmentRecommendations,
  getRecommendationHistory,
  getRecommendationsByAssessment,
} from '../services/recommendationService'
import './TreatmentRecommendations.css'

const formatDateTime = (value) => {
  if (!value) return 'Not available'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleString()
}

function TreatmentRecommendations({
  token,
  initialAssessmentId = null,
  initialRecommendation = null,
  patients = [],
  onBack,
  onLogout,
}) {
  const [activeRec, setActiveRec] = useState(initialRecommendation)
  const [history, setHistory] = useState([])
  const [loadingRec, setLoadingRec] = useState(
    Boolean(!initialRecommendation && initialAssessmentId && token)
  )
  const [loadingHistory, setLoadingHistory] = useState(Boolean(token))
  const [generatingId, setGeneratingId] = useState(null)
  const [error, setError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const loadHistory = useCallback(async () => {
    if (!token) return
    setLoadingHistory(true)
    try {
      const data = await getRecommendationHistory(token)
      const items = Array.isArray(data?.history) ? data.history : []
      setHistory(items)
      if (!initialRecommendation && !initialAssessmentId && items.length > 0 && items[0].response_payload) {
        setActiveRec((prev) => prev || items[0].response_payload)
      }
    } catch (err) {
      setError(err.message || 'Unable to load recommendation history.')
    } finally {
      setLoadingHistory(false)
    }
  }, [token, initialRecommendation, initialAssessmentId])

  useEffect(() => {
    if (!token) return
    let cancelled = false
    getRecommendationHistory(token)
      .then((data) => {
        if (cancelled) return
        const items = Array.isArray(data?.history) ? data.history : []
        setHistory(items)
        if (!initialRecommendation && !initialAssessmentId && items.length > 0 && items[0].response_payload) {
          setActiveRec((prev) => prev || items[0].response_payload)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || 'Unable to load recommendation history.')
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingHistory(false)
      })
    return () => {
      cancelled = true
    }
  }, [token, initialRecommendation, initialAssessmentId])

  useEffect(() => {
    if (initialRecommendation || !initialAssessmentId || !token) return
    let cancelled = false
    getRecommendationsByAssessment(initialAssessmentId, token)
      .then((data) => {
        if (!cancelled) setActiveRec(data)
      })
      .catch(async () => {
        try {
          const generated = await generateTreatmentRecommendations(
            { assessmentId: initialAssessmentId },
            token
          )
          if (!cancelled) {
            setActiveRec(generated)
            setSuccessMessage(
              `Treatment recommendations generated for Assessment #${initialAssessmentId}.`
            )
            const histData = await getRecommendationHistory(token)
            if (!cancelled && Array.isArray(histData?.history)) {
              setHistory(histData.history)
            }
          }
        } catch (genErr) {
          if (!cancelled) {
            setError(genErr.message || 'Unable to load or generate recommendations.')
          }
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingRec(false)
      })
    return () => {
      cancelled = true
    }
  }, [initialAssessmentId, initialRecommendation, token])

  const handleSelectHistoryItem = async (assessmentId) => {
    if (!assessmentId || !token) return
    try {
      setLoadingRec(true)
      setError('')
      setSuccessMessage('')
      const data = await getRecommendationsByAssessment(assessmentId, token)
      setActiveRec(data)
    } catch (err) {
      setError(err.message || `Unable to retrieve recommendations for Assessment #${assessmentId}.`)
    } finally {
      setLoadingRec(false)
    }
  }

  const handleGenerateForAssessment = async (assessmentId) => {
    if (!assessmentId || !token) return
    try {
      setGeneratingId(assessmentId)
      setError('')
      setSuccessMessage('')
      const generated = await generateTreatmentRecommendations(
        { assessmentId },
        token
      )
      setActiveRec(generated)
      setSuccessMessage(
        `Recommendations generated and saved for Assessment #${assessmentId}.`
      )
      await loadHistory()
    } catch (err) {
      setError(err.message || `Failed to generate recommendations for Assessment #${assessmentId}.`)
    } finally {
      setGeneratingId(null)
    }
  }

  const prediction = activeRec?.prediction || {}
  const risk = activeRec?.risk_assessment || {}
  const recContent = activeRec?.recommendations || {}
  const lifestyle = recContent?.lifestyle || activeRec?.lifestyle_advice?.categories || {}
  const healthcareItems = recContent?.healthcare || activeRec?.healthcare_recommendations?.recommendations || []
  const preventiveItems = recContent?.preventive_care || activeRec?.preventive_care?.suggestions || []
  const followUpItems = recContent?.follow_up || activeRec?.follow_up_guidance?.recommendations || []

  const riskLevel = risk?.risk_level || risk?.risk_category || 'Low'
  const emergencyDetected = Boolean(risk?.emergency_detected)
  const isUncertain = Boolean(prediction?.is_uncertain)

  return (
    <div className="tr-page-shell">
      {/* A. Page Header */}
      <header className="tr-header">
        <div className="tr-header-copy">
          <span className="tr-eyebrow">MEDASSIST AI · MODULE 5</span>
          <h1>Treatment Recommendations</h1>
          <p className="tr-subtitle">
            Preliminary, rule-based healthcare, preventive care, lifestyle, and follow-up
            guidance tailored to your symptom assessment, disease prediction, and risk profile.
          </p>
          {activeRec && (
            <div className="tr-header-meta">
              <span className="tr-meta-chip">
                Assessment Reference:{' '}
                <strong>
                  {activeRec.assessment_id != null
                    ? `#${activeRec.assessment_id}`
                    : 'Live Session'}
                </strong>
              </span>
              <span className="tr-meta-chip">
                Generated: <strong>{formatDateTime(activeRec.generated_at)}</strong>
              </span>
            </div>
          )}
        </div>

        <div className="tr-header-actions">
          <button type="button" className="tr-btn tr-btn-secondary" onClick={onBack}>
            ← Back to Dashboard
          </button>
          <button type="button" className="tr-btn tr-btn-outline" onClick={onLogout}>
            Logout
          </button>
        </div>
      </header>

      {/* Notifications */}
      {successMessage && (
        <div className="tr-banner tr-banner-success" role="status">
          <span>{successMessage}</span>
          <button
            type="button"
            className="tr-banner-close"
            onClick={() => setSuccessMessage('')}
            aria-label="Dismiss notification"
          >
            ×
          </button>
        </div>
      )}

      {error && (
        <div className="tr-banner tr-banner-error" role="alert">
          <span>{error}</span>
          <button
            type="button"
            className="tr-banner-close"
            onClick={() => setError('')}
            aria-label="Dismiss error"
          >
            ×
          </button>
        </div>
      )}

      {loadingRec && (
        <div className="tr-loading-card" role="status">
          <div className="tr-spinner" aria-hidden="true" />
          <p>Analyzing assessment results and loading treatment recommendations...</p>
        </div>
      )}

      <div className="tr-layout-grid">
        {/* Main Recommendations Column */}
        <div className="tr-main-column">
          {!activeRec && !loadingRec ? (
            <section className="tr-section-card tr-empty-hero">
              <h2>No Recommendation Selected</h2>
              <p>
                Select a previous recommendation from the history panel or generate
                recommendations from one of your saved symptom assessments.
              </p>
            </section>
          ) : (
            activeRec && (
              <>
                {/* B. Assessment Summary */}
                <section className="tr-section-card" aria-labelledby="tr-summary-heading">
                  <div className="tr-section-header">
                    <div>
                      <span className="tr-section-eyebrow">CLINICAL CONTEXT</span>
                      <h2 id="tr-summary-heading">Assessment Summary</h2>
                    </div>
                    <span className={`tr-risk-pill tr-risk-${riskLevel.toLowerCase()}`}>
                      Risk: {riskLevel}
                    </span>
                  </div>

                  {(riskLevel === 'High' || emergencyDetected) && (
                    <div className="tr-inline-alert tr-inline-alert-danger" role="alert">
                      <strong>High-Risk / Urgent Medical Notice:</strong>{' '}
                      {risk?.high_risk_warning ||
                        'Automated recommendations are not sufficient. Please seek prompt professional medical evaluation immediately.'}
                    </div>
                  )}

                  {isUncertain && (
                    <div className="tr-inline-alert tr-inline-alert-warn" role="status">
                      <strong>Uncertain Prediction Notice:</strong>{' '}
                      {prediction?.uncertainty_notice ||
                        'Prediction confidence is uncertain and should not be treated as a confirmed diagnosis. Professional medical evaluation is recommended.'}
                    </div>
                  )}

                  <div className="tr-summary-grid">
                    <div className="tr-summary-tile">
                      <span>Predicted Condition</span>
                      <strong>{prediction?.condition || 'Not available'}</strong>
                      <small>
                        {prediction?.is_confirmed
                          ? 'Confirmed'
                          : 'Unconfirmed (Preliminary Signal)'}
                      </small>
                    </div>

                    <div className="tr-summary-tile">
                      <span>Prediction Confidence</span>
                      <strong>
                        {prediction?.confidence ||
                          (prediction?.confidence_score != null
                            ? `${Math.round(prediction.confidence_score * 100)}%`
                            : 'Not available')}
                      </strong>
                      <small>
                        {isUncertain ? 'Marked as uncertain' : 'Rule & model context'}
                      </small>
                    </div>

                    <div className="tr-summary-tile">
                      <span>Risk Category</span>
                      <strong>{riskLevel}</strong>
                      <small>
                        {risk?.risk_score != null
                          ? `Risk score: ${risk.risk_score}/100`
                          : 'Module 4 risk assessment'}
                      </small>
                    </div>

                    <div className="tr-summary-tile">
                      <span>Severity & Emergency</span>
                      <strong>{risk?.severity_level || 'Not available'}</strong>
                      <small>
                        {emergencyDetected
                          ? `Emergency flag: ${risk?.emergency_level || 'URGENT'}`
                          : 'No emergency trigger matched'}
                      </small>
                    </div>
                  </div>

                  {Array.isArray(prediction?.symptoms) && prediction.symptoms.length > 0 && (
                    <div className="tr-symptom-strip">
                      <span className="tr-symptom-label">Reported Symptoms:</span>
                      <div className="tr-symptom-chips">
                        {prediction.symptoms.map((sym) => (
                          <span className="tr-symptom-chip" key={sym}>
                            {sym}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </section>

                {/* C. Healthcare Recommendations */}
                <HealthcareRecommendations
                  items={healthcareItems}
                  isUncertain={isUncertain}
                  emergencyPriority={riskLevel === 'High' || emergencyDetected}
                />

                {/* D. Preventive Care Suggestions */}
                <PreventiveCare
                  items={preventiveItems}
                  emergencyPriority={riskLevel === 'High' || emergencyDetected}
                />

                {/* E. Lifestyle Advice */}
                <LifestyleAdvice
                  lifestyle={lifestyle}
                  riskLevel={riskLevel}
                  emergencyDetected={emergencyDetected}
                />

                {/* F. Follow-up Guidance */}
                <FollowUpGuidance
                  items={followUpItems}
                  summary={activeRec?.follow_up_summary}
                  riskLevel={riskLevel}
                  emergencyDetected={emergencyDetected}
                />

                {/* G. Medical Disclaimer */}
                <section className="tr-disclaimer-card" aria-label="Medical Disclaimer">
                  <h3>Medical Disclaimer</h3>
                  <p>
                    {activeRec?.medical_disclaimer ||
                      'These recommendations provide preliminary healthcare guidance and do not replace professional medical evaluation, diagnosis, or treatment.'}
                  </p>
                </section>
              </>
            )
          )}
        </div>

        {/* H. Recommendation History & Assessment Selector Sidebar */}
        <aside className="tr-sidebar" aria-label="Recommendation History and Assessments">
          <section className="tr-section-card">
            <div className="tr-section-header">
              <div>
                <span className="tr-section-eyebrow">PAST ASSESSMENTS</span>
                <h2>Recommendation History</h2>
              </div>
              <button
                type="button"
                className="tr-link-btn"
                onClick={loadHistory}
                disabled={loadingHistory}
              >
                {loadingHistory ? 'Refreshing...' : 'Refresh'}
              </button>
            </div>

            {loadingHistory && history.length === 0 ? (
              <p className="tr-muted">Loading recommendation history...</p>
            ) : history.length === 0 ? (
              <div className="tr-empty-box">
                No saved recommendation history yet. Generate recommendations from a saved
                assessment below.
              </div>
            ) : (
              <ul className="tr-history-list">
                {history.map((item) => {
                  const isActive = activeRec?.assessment_id === item.assessment_id
                  const itemRisk = item.risk_level || 'Low'
                  return (
                    <li key={item.session_id}>
                      <button
                        type="button"
                        className={`tr-history-item ${isActive ? 'is-active' : ''}`}
                        onClick={() => handleSelectHistoryItem(item.assessment_id)}
                      >
                        <div className="tr-history-top">
                          <strong>Assessment #{item.assessment_id}</strong>
                          <span className={`tr-risk-pill tr-risk-${itemRisk.toLowerCase()}`}>
                            {itemRisk}
                          </span>
                        </div>
                        <p className="tr-history-condition">
                          {item.predicted_condition || 'General Assessment'}
                          {item.is_uncertain ? ' (Uncertain)' : ''}
                        </p>
                        <div className="tr-history-meta">
                          <span>{item.recommendation_count} items</span>
                          <span>{formatDateTime(item.generated_at)}</span>
                        </div>
                      </button>
                    </li>
                  )
                })}
              </ul>
            )}
          </section>

          <section className="tr-section-card">
            <div className="tr-section-header">
              <div>
                <span className="tr-section-eyebrow">GENERATE NEW</span>
                <h2>My Saved Assessments</h2>
              </div>
            </div>

            {patients.length === 0 ? (
              <div className="tr-empty-box">
                No saved symptom records yet. Submit a symptom check from the dashboard to
                generate recommendations.
              </div>
            ) : (
              <ul className="tr-assessment-list">
                {patients.map((patient) => (
                  <li className="tr-assessment-item" key={patient.id}>
                    <div>
                      <strong>Assessment #{patient.id}</strong>
                      <p className="tr-muted">
                        {Array.isArray(patient.symptoms)
                          ? patient.symptoms.join(', ')
                          : patient.symptoms}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="tr-btn tr-btn-primary tr-btn-sm"
                      disabled={generatingId === patient.id}
                      onClick={() => handleGenerateForAssessment(patient.id)}
                    >
                      {generatingId === patient.id ? 'Generating...' : 'Generate'}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </aside>
      </div>
    </div>
  )
}

export default TreatmentRecommendations
