import { useState } from 'react'
import { downloadHealthReport } from '../services/api'
import './PatientResults.css'

function PatientResults({ patient, prediction, riskAssessment, riskAssessmentError, recommendations, recommendationsError, healthReport, healthReportError, token, onBack, onLogout }) {
  const topPredictions = prediction?.prediction_result?.top_predictions || []
  const [isDownloading, setIsDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState('')

  const handleDownloadReport = async () => {
    if (!healthReport?.report_id) return

    try {
      setIsDownloading(true)
      setDownloadError('')

      const pdfBlob = await downloadHealthReport(healthReport.report_id, token)
      const fileUrl = window.URL.createObjectURL(pdfBlob)
      const link = document.createElement('a')

      link.href = fileUrl
      link.download = `MedAssist_Health_Report_${healthReport.report_id}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(fileUrl)
    } catch (error) {
      setDownloadError(error.message || 'Unable to download the report.')
    } finally {
      setIsDownloading(false)
    }
  }

  const getScore = (value) => {
    const score = Number.parseFloat(String(value ?? '0'))
    return Number.isFinite(score) ? Math.min(100, Math.max(0, score)) : 0
  }

  const severity = riskAssessment?.severity_level || 'Not available'
  const emergencyDetected = Boolean(riskAssessment?.emergency_detected)

  const riskScore = riskAssessment?.risk_score
  const riskCategory = riskAssessment?.risk_category
  const riskScoreBreakdown =
  riskAssessment?.risk_score_breakdown ||
  riskAssessment?.score_breakdown ||
  {}


  const healthcareData = recommendations?.healthcare_recommendations
  const healthcareItems = healthcareData?.recommendations || []
  const preventiveData = recommendations?.preventive_care
  const preventiveItems = preventiveData?.suggestions || []
  const lifestyleCategories = recommendations?.lifestyle_advice?.categories || {}

  const displayRecommendation = (item) => {
    if (typeof item === 'string') return item
    if (!item || typeof item !== 'object') return String(item ?? '')
    return item.recommendation_text || item.recommendation ||
      item.description || item.title || JSON.stringify(item)
  }


  return (
    <main className="patient-results-page">
      <header className="results-header">
        <div>
          <p className="results-eyebrow">MEDASSIST AI</p>
          <h1>Patient Analysis Results</h1>
          <p className="results-subtitle">
            Review your submitted information and assessment results.
          </p>
        </div>
        <div className="results-header-actions">
          <button className="results-back-button" onClick={onBack}>
            ← Back to Symptoms
          </button>
          <button className="results-logout-button" onClick={onLogout}>
            Logout
          </button>
        </div>
      </header>

      <section className="results-summary-grid">
        <article className="results-summary-card">
          <span className="results-card-label">Severity Level</span>
          <strong className={`severity-value severity-${severity.toLowerCase()}`}>
            {severity}
          </strong>
          <span className="results-card-hint">Prototype assessment</span>
        </article>

        <article className="results-summary-card">
          <span className="results-card-label">Emergency Warning</span>
          <strong className={emergencyDetected ? 'emergency-value' : 'normal-value'}>
            {emergencyDetected ? 'Warning detected' : 'No warning matched'}
          </strong>
          <span className="results-card-hint">
            {riskAssessment?.emergency_level || 'Not available'}
          </span>
        </article>

        <article className="results-summary-card">
          <span className="results-card-label">Symptoms Reported</span>
          <strong className="results-number">
            {patient?.symptoms?.length || 0}
          </strong>
          <span className="results-card-hint">Selected symptoms</span>
        </article>

        <article className="results-summary-card">
          <span className="results-card-label">Duration</span>
          <strong className="results-number">
            {patient?.duration_days ?? 0} days
          </strong>
          <span className="results-card-hint">Reported duration</span>
        </article>
      </section>

      {emergencyDetected && (
        <section className="results-emergency-alert" role="alert">
          <h2>⚠ Emergency Warning Detected</h2>
          <p>
            {riskAssessment?.emergency_message ||
              'Warning symptoms were detected. Seek immediate medical attention.'}
          </p>
          {riskAssessment?.matched_symptoms?.length > 0 && (
            <p>
              <strong>Matched symptoms:</strong>{' '}
              {riskAssessment.matched_symptoms.join(', ')}
            </p>
          )}
        </section>
      )}

      {riskAssessmentError && (
        <section className="results-emergency-alert" role="alert">
          <h2>Risk Assessment Unavailable</h2>
          <p>{riskAssessmentError}</p>
        </section>
      )}

      <section className="results-panel">
        <div className="results-panel-heading">
          <div>
            <p className="results-eyebrow">MACHINE LEARNING OUTPUT</p>
            <h2>Disease Prediction</h2>
          </div>
          <span className="results-panel-tag">Top 3 matches</span>
        </div>

        <p className="results-primary-prediction">
          Primary Prediction:{' '}
          <strong>
            {prediction?.prediction_result?.prediction || 'Not available'}
          </strong>
        </p>

        {topPredictions.length > 0 ? (
          <div className="results-chart">
            {topPredictions.map((item, index) => {
              const score = getScore(item.probability_percent)

              return (
                <div className="results-chart-item" key={`${item.disease}-${index}`}>
                  <div className="results-chart-label">
                    <strong>{index + 1}. {item.disease}</strong>
                    <span>{item.probability_percent ?? 'Not available'}</span>
                  </div>
                  <div
                    className="results-chart-track"
                    role="img"
                    aria-label={`${item.disease}: model score ${item.probability_percent ?? 'not available'}`}
                  >
                    <div
                      className="results-chart-bar"
                      style={{ width: `${score}%` }}
                    />
                  </div>
                  {item.category && (
                    <p className="results-chart-category">{item.category}</p>
                  )}
                  {item.clinical_reason && (
                    <p className="results-chart-reason">{item.clinical_reason}</p>
                  )}
                  {item.matched_symptoms?.length > 0 && (
                    <p className="results-chart-reason">
                      <strong>Matched symptoms:</strong>{' '}
                      {item.matched_symptoms.join(', ')}
                    </p>
                  )}
                </div>
              )
            })}
          </div>
        ) : (
          <p>Prediction details are not available.</p>
        )}

        <p className="results-score-note">
          These bars represent model scores, not clinically validated probabilities
          or confirmed disease likelihood.
        </p>

        {prediction?.prediction_result?.recommended_action && (
          <div className="results-recommendation">
            <strong>Unverified model-generated educational suggestion</strong>
            <p>{prediction.prediction_result.recommended_action}</p>
            <p className="results-recommendation-note">
              This is unverified model output, not a prescription or treatment
              instruction. Consult a qualified healthcare professional.
            </p>
          </div>
        )}
      </section>


<section className="results-panel">
  <div className="results-panel-heading">
    <div>
      <p className="results-eyebrow">MODULE 4</p>
      <h2>Risk and Emergency Assessment</h2>
    </div>
  </div>

  {riskAssessment ? (
    <>
      <div className="results-assessment-grid">
        <div>
          <span>Severity</span>
          <strong>{riskAssessment.severity_level || 'Not available'}</strong>
        </div>

        <div>
          <span>Symptom count</span>
          <strong>{riskAssessment.symptom_count ?? 'Not available'}</strong>
        </div>

        <div>
          <span>Emergency level</span>
          <strong>{riskAssessment.emergency_level || 'Not available'}</strong>
        </div>

        <div>
          <span>Risk score</span>
          <strong>
            {riskScore != null ? `${riskScore}/100` : 'Not calculated'}
          </strong>
        </div>

        <div>
          <span>Risk category</span>
          <strong>{riskCategory || 'Not calculated'}</strong>
        </div>
      </div>

      <h3>Risk Score Breakdown</h3>

      {Object.keys(riskScoreBreakdown).length > 0 ? (
        <div className="results-assessment-grid">
          {Object.entries(riskScoreBreakdown).map(([key, value]) => (
            <div key={key}>
              <span>
                {key
                  .replace(/_points$/, '')
                  .replaceAll('_', ' ')
                  .replace(/\b\w/g, (letter) => letter.toUpperCase())}
              </span>
              <strong>{value} points</strong>
            </div>
          ))}
        </div>
      ) : (
        <p>Risk score breakdown is not available.</p>
      )}
    </>
  ) : (
    <p>Risk assessment details are not available.</p>
  )}

  {riskAssessment?.assessment_notice && (
    <p className="results-disclaimer">
      {riskAssessment.assessment_notice}
    </p>
  )}
</section>



      <section className="results-panel">
        <p className="results-eyebrow">MODULE 5</p>
        <h2>Healthcare Recommendations</h2>

        {recommendationsError ? (
          <p role="alert">{recommendationsError}</p>
        ) : recommendations ? (
          <>
            {healthcareData?.message && <p>{healthcareData.message}</p>}
            {healthcareItems.length > 0 ? (
              <ul>
                {healthcareItems.map((item, index) => (
                  <li key={`healthcare-${index}`}>{displayRecommendation(item)}</li>
                ))}
              </ul>
            ) : (
              <p>{healthcareData?.status || 'No healthcare recommendations returned.'}</p>
            )}

            <h3>Preventive Care Suggestions</h3>
            {preventiveData?.message && <p>{preventiveData.message}</p>}
            {preventiveItems.length > 0 ? (
              <ul>
                {preventiveItems.map((item, index) => (
                  <li key={`preventive-${item.recommendation_id ?? index}`}>
                    <strong>{item.condition_name || 'General'}:</strong>{' '}
                    {displayRecommendation(item)}
                    {item.source && <span> (Source: {item.source})</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p>No preventive care suggestions returned.</p>
            )}


<h3>Lifestyle Advice</h3>
{emergencyDetected ? (
  <p role="alert">
    Routine lifestyle advice is suppressed due to emergency priority.
    Please seek immediate medical attention or contact local emergency services.
  </p>
) : Object.keys(lifestyleCategories).length > 0 ? (
  <div className="lifestyle-grid">
    {Object.entries(lifestyleCategories).map(([category, items]) => {
      const lifestyleInfo = {
        diet_nutrition: {
          icon: '🥗',
          title: 'Diet & Nutrition',
          description: 'Healthy food and nutrition habits',
        },
        physical_activity: {
          icon: '🏃',
          title: 'Physical Activity',
          description: 'Movement and daily activity',
        },
        sleep_rest: {
          icon: '😴',
          title: 'Sleep & Rest',
          description: 'Healthy sleep and recovery habits',
        },
        general_wellness: {
          icon: '🌿',
          title: 'General Wellness',
          description: 'Everyday healthy lifestyle habits',
        },
      }

      const info = lifestyleInfo[category] || {
        icon: '💚',
        title: category.replaceAll('_', ' '),
        description: 'Lifestyle suggestions',
      }

      const adviceItems = Array.isArray(items) ? items : [items]

      return (
        <div className="lifestyle-card" key={category}>
          <div className="lifestyle-card-heading">
            <span className="lifestyle-icon">{info.icon}</span>
            <div>
              <h4>{info.title}</h4>
              <p>{info.description}</p>
            </div>
          </div>

          <ul>
            {adviceItems.map((item, index) => (
              <li key={`${category}-${index}`}>
                {displayRecommendation(item)}
              </li>
            ))}
          </ul>
        </div>
      )
    })}
  </div>
) : (
  <p>Lifestyle advice is not available.</p>
)}

            {recommendations.medical_disclaimer && (
              <p className="results-disclaimer">{recommendations.medical_disclaimer}</p>
            )}
          </>
        ) : (
          <p>Module 5 recommendations are not available yet.</p>
        )}
      </section>

      <section className="results-panel">
        <h2>Patient Information</h2>
        <div className="results-assessment-grid">
          <div><span>Age</span><strong>{patient?.age ?? 'Not available'}</strong></div>
          <div><span>Gender</span><strong>{patient?.gender || 'Not available'}</strong></div>
          <div><span>Blood pressure</span><strong>{patient?.blood_pressure || 'Not available'}</strong></div>
          <div><span>Cholesterol</span><strong>{patient?.cholesterol_level || 'Not available'}</strong></div>
        </div>
        <div className="results-symptoms">
          <strong>Reported symptoms</strong>
          <div className="results-symptom-list">
            {(patient?.symptoms || []).map((symptom) => (
              <span key={symptom}>{symptom}</span>
            ))}
          </div>
        </div>
      </section>

      <section className="results-panel health-report-panel">
        <h2>Health Report</h2>

        {healthReport ? (
          <>
            <p className="health-report-success">
              Your health assessment report has been saved successfully.
            </p>
            <p><strong>Report ID:</strong> {healthReport.report_id}</p>
            <p><strong>Report title:</strong> {healthReport.report_title}</p>
            <button
              className="health-report-download-button"
              onClick={handleDownloadReport}
              disabled={isDownloading}
            >
              {isDownloading ? 'Preparing PDF...' : 'Download Health Report (PDF)'}
            </button>
            {downloadError && (
              <p className="health-report-error">{downloadError}</p>
            )}
          </>
        ) : (
          <p className="health-report-error">
            {healthReportError || 'Health report is not available.'}
          </p>
        )}
      </section>

      <p className="results-medical-disclaimer">
        Educational decision-support demonstration only. Model predictions and
        prototype assessment rules are not medical diagnoses or validated triage.
        Do not delay urgent medical care while using this application.
      </p>

      <footer className="results-footer">
        © 2026 MedAssist AI | Educational Healthcare Project
      </footer>
    </main>
  )
}

export default PatientResults
