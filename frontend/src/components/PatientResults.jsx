
import { useState } from 'react'
import { downloadHealthReport } from '../services/api'
import './PatientResults.css'

function PatientResults({
  patient,
  prediction,
  predictionError,
  symptomCorrelation,
  symptomCorrelationError,
  riskAssessment,
  doctorAssignment,
  riskAssessmentError,
  recommendations,
  recommendationsError,
  healthReport,
  healthReportError,
  token,
  onBack,
  onLogout,
}) {
  const [isDownloading, setIsDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState('')

  const handleDownloadReport = async () => {
    if (!healthReport?.report_id) return

    try {
      setIsDownloading(true)
      setDownloadError('')

      const pdfBlob = await downloadHealthReport(
        healthReport.report_id,
        token
      )

      const fileUrl = window.URL.createObjectURL(pdfBlob)
      const link = document.createElement('a')

      link.href = fileUrl
      link.download = `MedAssist_Health_Report_${healthReport.report_id}.pdf`

      document.body.appendChild(link)
      link.click()
      link.remove()

      window.URL.revokeObjectURL(fileUrl)
    } catch (error) {
      setDownloadError(
        error.message || 'Unable to download the report.'
      )
    } finally {
      setIsDownloading(false)
    }
  }

  // Module 3 - Expanded Disease Prediction
  const severity =
    riskAssessment?.severity_level || 'Not available'

  const predictionData =
    prediction?.prediction_result || {}

  const primaryPrediction =
    predictionData.primary_prediction ||
    predictionData.top_predictions?.[0] ||
    null

  const topPredictions = Array.isArray(
    predictionData.top_predictions
  )
    ? predictionData.top_predictions
    : []

  // Format numeric or string model scores consistently.
  const formatModelScore = (value) => {
    if (value === null || value === undefined || value === '') {
      return 'N/A'
    }

    const score = String(value).trim()

    if (score.endsWith('%')) {
      return score
    }

    const numericScore = Number(score)

    if (Number.isFinite(numericScore)) {
      return `${numericScore}%`
    }

    return `${score}%`
  }

  const emergencyDetected = Boolean(
    riskAssessment?.emergency_detected
  )

  const assignedDoctor = doctorAssignment?.assignment
  const assignmentStatus = doctorAssignment?.status

  const emergencyFollowUp =
    doctorAssignment?.emergency_follow_up === true

  const riskScore = riskAssessment?.risk_score
  const riskCategory = riskAssessment?.risk_category

  const riskScoreBreakdown =
    riskAssessment?.risk_score_breakdown ||
    riskAssessment?.score_breakdown ||
    {}

  const healthcareData =
    recommendations?.healthcare_recommendations

  const healthcareItems =
    healthcareData?.recommendations || []

  const preventiveData =
    recommendations?.preventive_care

  const preventiveItems =
    preventiveData?.suggestions || []

  const lifestyleCategories =
    recommendations?.lifestyle_advice?.categories || {}

  // Module 2 - Symptom Correlation and Medical History
  const correlationAnalysis =
    symptomCorrelation?.correlation_analysis

  const correlationDataset =
    correlationAnalysis?.dataset || {}

  const symptomMapping =
    correlationAnalysis?.mapping || {}

  const matchedSymptoms = Array.isArray(
    symptomMapping.matched
  )
    ? symptomMapping.matched
    : []

  const reviewRequiredSymptoms = Array.isArray(
    symptomMapping.review_required
  )
    ? symptomMapping.review_required
    : []

  const unsupportedSymptoms = Array.isArray(
    symptomMapping.unsupported
  )
    ? symptomMapping.unsupported
    : []

  const featureFrequencies = Array.isArray(
    correlationAnalysis?.feature_frequencies
  )
    ? correlationAnalysis.feature_frequencies
    : []

  const coOccurrences = Array.isArray(
    correlationAnalysis?.co_occurrences
  )
    ? correlationAnalysis.co_occurrences
    : []

  const medicalHistory =
    symptomCorrelation?.medical_history || {}

  const previousAssessments = Array.isArray(
    medicalHistory.previous_assessments
  )
    ? medicalHistory.previous_assessments
    : []

  const currentAssessment =
    symptomCorrelation?.current_assessment || {}

  const formatFeature = (value) => {
    if (!value) return 'Not available'

    return String(value)
      .replaceAll('_', ' ')
      .replace(/\b\w/g, (letter) => letter.toUpperCase())
  }

  const formatDate = (value) => {
    if (!value) return 'Date not available'

    const date = new Date(value)

    if (Number.isNaN(date.getTime())) {
      return String(value)
    }

    return date.toLocaleString()
  }

  const displayRecommendation = (item) => {
    if (typeof item === 'string') return item

    if (!item || typeof item !== 'object') {
      return String(item ?? '')
    }

    return (
      item.recommendation_text ||
      item.recommendation ||
      item.description ||
      item.title ||
      JSON.stringify(item)
    )
  }

  // Convert backend status values into readable display labels.
  const formatStatus = (status) => {
    if (!status) return 'Status not available'

    return String(status)
      .split('_')
      .map(
        (word) =>
          word.charAt(0).toUpperCase() + word.slice(1)
      )
      .join(' ')
  }

  return (
    <main className="patient-results-page">
      {/* Header */}
      <header className="results-header">
        <div>
          <p className="results-eyebrow">MEDASSIST AI</p>

          <h1>Patient Analysis Results</h1>

          <p className="results-subtitle">
            Review your submitted information and assessment results.
          </p>
        </div>

        <div className="results-header-actions">
          <button
            className="results-back-button"
            onClick={onBack}
          >
            ← Back to Symptoms
          </button>

          <button
            className="results-logout-button"
            onClick={onLogout}
          >
            Logout
          </button>
        </div>
      </header>

      {/* Prediction Error */}
      {predictionError && (
        <section className="results-panel" role="status">
          <h2>Disease Prediction Unavailable</h2>

          <p>{predictionError}</p>

          <p>
            Your saved patient information and Module 4 risk
            assessment are displayed separately. Disease
            prediction is not available for this submission.
          </p>
        </section>
      )}

      {/* Module 3 - Expanded Disease Prediction */}
      <section className="results-panel disease-prediction-panel">
        <div className="results-panel-heading">
          <div>
            <p className="results-eyebrow">MODULE 3</p>
            <h2>Disease Prediction Analysis</h2>
          </div>

          <span className="results-panel-tag">
            {primaryPrediction
              ? 'Prediction completed'
              : 'Unavailable'}
          </span>
        </div>

        {predictionError ? (
          <p role="alert">{predictionError}</p>
        ) : primaryPrediction ? (
          <>
            {/* Primary Prediction */}
            <div className="primary-prediction-card">
              <span className="prediction-rank-label">
                TOP-RANKED MODEL RESULT
              </span>

              <h3>
                {primaryPrediction.disease || 'Not available'}
              </h3>

              <div className="prediction-score">
                <strong>
                  {formatModelScore(
                    primaryPrediction.probability_percent
                  )}
                </strong>

                <span>Experimental model score</span>
              </div>

              <p>
                <strong>Category:</strong>{' '}
                {primaryPrediction.category || 'Not available'}
              </p>

              <p>
                <strong>Model explanation:</strong>{' '}
                {primaryPrediction.clinical_reason ||
                  'Not available'}
              </p>
            </div>

            {/* Top Predictions */}
            <h3>Top Disease Predictions</h3>

            <div className="prediction-ranking-list">
              {topPredictions.map((item, index) => (
                <article
                  className="prediction-ranking-card"
                  key={`${item.disease}-${item.rank || index}`}
                >
                  <div className="prediction-ranking-heading">
                    <span>
                      #{item.rank || index + 1}
                    </span>

                    <strong>
                      {item.disease || 'Not available'}
                    </strong>

                    <strong>
                      {formatModelScore(
                        item.probability_percent
                      )}
                    </strong>
                  </div>

                  <div className="prediction-score-track">
                    <div
                      className="prediction-score-fill"
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(
                            100,
                            Number(item.probability || 0) * 100
                          )
                        )}%`,
                      }}
                    />
                  </div>

                  <p>
                    {item.category ||
                      'Category unavailable'}
                  </p>
                </article>
              ))}
            </div>

            {/* Prediction Details */}
            <div className="prediction-details">
              <h3>Prediction Details</h3>

              <p>
                <strong>Possible cause:</strong>{' '}
                {primaryPrediction.cause || 'Not available'}
              </p>

              <p>
                <strong>Pathophysiology:</strong>{' '}
                {primaryPrediction.pathophysiology ||
                  'Not available'}
              </p>

              <p>
                <strong>Symptoms considered:</strong>
              </p>

              <div className="prediction-symptom-list">
                {(
                  primaryPrediction.matched_symptoms || []
                ).map((symptom, index) => (
                  <span key={`${symptom}-${index}`}>
                    {symptom}
                  </span>
                ))}
              </div>

              <p>
                <strong>Suggested next step:</strong>{' '}
                {primaryPrediction.recommended_action ||
                  'Consult a qualified healthcare professional.'}
              </p>
            </div>

            {/* Medical Disclaimer */}
            <div className="prediction-disclaimer">
              <strong>Important medical disclaimer</strong>

              <p>
                {predictionData.notice ||
                  prediction?.notice ||
                  'This is an experimental educational model result, not a diagnosis or clinically validated probability. Consult a qualified healthcare professional.'}
              </p>

              <p>
                The disease prediction model does not assess
                emergency urgency. Follow the separate emergency
                warning and seek urgent medical care when indicated.
              </p>
            </div>
          </>
        ) : (
          <p>
            Disease prediction is not available for this assessment.
          </p>
        )}
      </section>

      {/* Summary Cards */}
      <section className="results-summary-grid">
        <article className="results-summary-card">
          <span className="results-card-label">
            Severity Level
          </span>

          <strong
            className={`severity-value severity-${severity.toLowerCase()}`}
          >
            {severity}
          </strong>

          <span className="results-card-hint">
            Prototype assessment
          </span>
        </article>

        <article className="results-summary-card">
          <span className="results-card-label">
            Emergency Warning
          </span>

          <strong
            className={
              emergencyDetected
                ? 'emergency-value'
                : 'normal-value'
            }
          >
            {emergencyDetected
              ? 'Warning detected'
              : 'No warning matched'}
          </strong>

          <span className="results-card-hint">
            {riskAssessment?.emergency_level || 'Not available'}
          </span>
        </article>

        <article className="results-summary-card">
          <span className="results-card-label">
            Symptoms Reported
          </span>

          <strong className="results-number">
            {patient?.symptoms?.length || 0}
          </strong>

          <span className="results-card-hint">
            Selected symptoms
          </span>
        </article>

        <article className="results-summary-card">
          <span className="results-card-label">
            Duration
          </span>

          <strong className="results-number">
            {patient?.duration_days ?? 0} days
          </strong>

          <span className="results-card-hint">
            Reported duration
          </span>
        </article>
      </section>

      {/* Emergency Warning */}
      {emergencyDetected && (
        <section
          className="results-emergency-alert"
          role="alert"
        >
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
        <section
          className="results-emergency-alert"
          role="alert"
        >
          <h2>Risk Assessment Unavailable</h2>
          <p>{riskAssessmentError}</p>
        </section>
      )}

      {/* Doctor Assignment */}
      <section className="specialist-assignment-panel">
        <div className="results-panel-heading">
          <div>
            <p className="results-eyebrow">
              SPECIALIST ROUTING
            </p>

            <h2>Doctor Assignment</h2>
          </div>

          <span className="results-panel-tag">
            {assignedDoctor
              ? 'Assigned'
              : formatStatus(assignmentStatus)}
          </span>
        </div>

        {assignedDoctor ? (
          <>
            <div className="specialist-assignment-details">
              <div className="specialist-doctor-icon">
                +
              </div>

              <div>
                <strong>
                  {assignedDoctor.doctor_name ||
                    'Doctor assigned'}
                </strong>

                <p>
                  {assignedDoctor.specialization ||
                    'Specialization not provided'}
                </p>

                <span>
                  {emergencyFollowUp
                    ? 'Emergency-priority specialist follow-up.'
                    : 'Suggested using your predicted disease category.'}
                </span>
              </div>
            </div>

            {doctorAssignment?.message && (
              <p
                role={emergencyFollowUp ? 'alert' : undefined}
              >
                {doctorAssignment.message}
              </p>
            )}
          </>
        ) : (
          <div className="specialist-assignment-message">
            <strong>
              {assignmentStatus === 'emergency_priority'
                ? 'Emergency care takes priority'
                : 'Specialist assignment not completed'}
            </strong>

            <p>
              {doctorAssignment?.message ||
                'Assignment status is not available.'}
            </p>
          </div>
        )}

        <p className="specialist-assignment-note">
          Specialist routing is based on experimental prediction,
          not a confirmed diagnosis. It does not replace or delay
          urgent medical care.
        </p>
      </section>

      {/* Module 4 - Risk and Emergency Assessment */}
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
                <strong>
                  {riskAssessment.severity_level ||
                    'Not available'}
                </strong>
              </div>

              <div>
                <span>Symptom count</span>
                <strong>
                  {riskAssessment.symptom_count ??
                    'Not available'}
                </strong>
              </div>

              <div>
                <span>Emergency level</span>
                <strong>
                  {riskAssessment.emergency_level ||
                    'Not available'}
                </strong>
              </div>

              <div>
                <span>Risk score</span>
                <strong>
                  {riskScore != null
                    ? `${riskScore}/100`
                    : 'Not calculated'}
                </strong>
              </div>

              <div>
                <span>Risk category</span>
                <strong>
                  {riskCategory || 'Not calculated'}
                </strong>
              </div>
            </div>

            <h3>Risk Score Breakdown</h3>

            {Object.keys(riskScoreBreakdown).length > 0 ? (
              <div className="results-assessment-grid">
                {Object.entries(riskScoreBreakdown).map(
                  ([key, value]) => (
                    <div key={key}>
                      <span>
                        {key
                          .replace(/_points$/, '')
                          .replaceAll('_', ' ')
                          .replace(/\b\w/g, (letter) =>
                            letter.toUpperCase()
                          )}
                      </span>

                      <strong>{value} points</strong>
                    </div>
                  )
                )}
              </div>
            ) : (
              <p>
                Risk score breakdown is not available.
              </p>
            )}
          </>
        ) : (
          <p>
            Risk assessment details are not available.
          </p>
        )}

        {riskAssessment?.assessment_notice && (
          <p className="results-disclaimer">
            {riskAssessment.assessment_notice}
          </p>
        )}
      </section>

      {/* Module 2 - Symptom Correlation and Medical History */}
      <section className="results-panel">
        <div className="results-panel-heading">
          <div>
            <p className="results-eyebrow">MODULE 2</p>
            <h2>
              Symptom Correlation and Medical History
            </h2>
          </div>

          <span className="results-panel-tag">
            {symptomCorrelation?.status === 'success'
              ? 'Analysis completed'
              : 'Status unavailable'}
          </span>
        </div>

        {symptomCorrelationError ? (
          <p role="alert">{symptomCorrelationError}</p>
        ) : symptomCorrelation ? (
          <>
            {/* Current Assessment */}
            <h3>Current Assessment</h3>

            <div className="results-assessment-grid">
              <div>
                <span>Assessment record ID</span>
                <strong>
                  {currentAssessment.patient_symptom_id ??
                    'Not available'}
                </strong>
              </div>

              <div>
                <span>Duration</span>
                <strong>
                  {currentAssessment.duration_days != null
                    ? `${currentAssessment.duration_days} days`
                    : 'Not available'}
                </strong>
              </div>

              <div>
                <span>Symptoms submitted</span>
                <strong>
                  {Array.isArray(currentAssessment.symptoms)
                    ? currentAssessment.symptoms.length
                    : 0}
                </strong>
              </div>

              <div>
                <span>Previous assessments</span>
                <strong>
                  {medicalHistory.previous_assessment_count ??
                    previousAssessments.length}
                </strong>
              </div>
            </div>

            {Array.isArray(currentAssessment.symptoms) &&
              currentAssessment.symptoms.length > 0 && (
                <div className="results-symptoms">
                  <strong>
                    Symptoms included in this assessment
                  </strong>

                  <div className="results-symptom-list">
                    {currentAssessment.symptoms.map(
                      (symptom, index) => (
                        <span
                          key={`module2-current-${index}`}
                        >
                          {formatFeature(symptom)}
                        </span>
                      )
                    )}
                  </div>
                </div>
              )}

            {/* Dataset Information */}
            <h3>Reference Dataset Information</h3>

            <div className="results-assessment-grid">
              <div>
                <span>Dataset</span>
                <strong>
                  {correlationDataset.name || 'Not available'}
                </strong>
              </div>

              <div>
                <span>Total records</span>
                <strong>
                  {correlationDataset.total_records ??
                    'Not available'}
                </strong>
              </div>

              <div>
                <span>Correlation features</span>
                <strong>
                  {correlationDataset.correlation_feature_count ??
                    'Not available'}
                </strong>
              </div>
            </div>

            {/* Symptom Mapping */}
            <h3>Symptom Mapping Results</h3>

            <div className="results-assessment-grid">
              <div>
                <span>Matched symptoms</span>
                <strong>{matchedSymptoms.length}</strong>
              </div>

              <div>
                <span>Review required</span>
                <strong>
                  {reviewRequiredSymptoms.length}
                </strong>
              </div>

              <div>
                <span>
                  Unsupported by correlation dataset
                </span>
                <strong>{unsupportedSymptoms.length}</strong>
              </div>
            </div>

            {matchedSymptoms.length > 0 && (
              <>
                <h4>Matched Symptoms</h4>

                <ul>
                  {matchedSymptoms.map((item, index) => (
                    <li key={`matched-${index}`}>
                      <strong>
                        {formatFeature(item.symptom)}
                      </strong>
                      {' → '}
                      {formatFeature(item.dataset_feature)}
                    </li>
                  ))}
                </ul>
              </>
            )}

            {reviewRequiredSymptoms.length > 0 && (
              <>
                <h4>Symptoms Requiring Review</h4>

                <ul>
                  {reviewRequiredSymptoms.map(
                    (item, index) => (
                      <li key={`review-${index}`}>
                        {typeof item === 'string'
                          ? formatFeature(item)
                          : `${formatFeature(item.symptom)}${
                              item.reason
                                ? ` — ${item.reason}`
                                : ''
                            }`}
                      </li>
                    )
                  )}
                </ul>
              </>
            )}

            {unsupportedSymptoms.length > 0 && (
              <>
                <h4>
                  Symptoms Not Supported by This Correlation Dataset
                </h4>

                <ul>
                  {unsupportedSymptoms.map((item, index) => (
                    <li key={`unsupported-${index}`}>
                      {formatFeature(
                        typeof item === 'string'
                          ? item
                          : item.symptom
                      )}
                    </li>
                  ))}
                </ul>
              </>
            )}

            {/* Feature Frequencies */}
            <h3>Dataset Symptom Frequencies</h3>

            {featureFrequencies.length > 0 ? (
              <div className="results-assessment-grid">
                {featureFrequencies.map((item, index) => (
                  <div key={`frequency-${index}`}>
                    <span>
                      {formatFeature(item.feature)}
                    </span>

                    <strong>
                      {item.positive_records ?? 0} /{' '}
                      {item.total_records ??
                        correlationDataset.total_records ??
                        0}
                    </strong>

                    <span>
                      Prevalence:{' '}
                      {item.prevalence_percent ?? 'N/A'}%
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p>
                No symptom frequency results are available.
              </p>
            )}

            {/* Co-occurrence Results */}
            <h3>Symptom Co-occurrence</h3>

            {coOccurrences.length > 0 ? (
              <div className="results-assessment-grid">
                {coOccurrences.map((item, index) => (
                  <div key={`co-occurrence-${index}`}>
                    <span>
                      {formatFeature(item.feature_a)} +{' '}
                      {formatFeature(item.feature_b)}
                    </span>

                    <strong>
                      {item.co_occurrence_records ?? 0} records
                    </strong>

                    <span>
                      Dataset prevalence:{' '}
                      {item.dataset_prevalence_percent ??
                        'N/A'}%
                    </span>

                    <span>
                      Jaccard similarity:{' '}
                      {item.jaccard_percent ?? 'N/A'}%
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p>
                No symptom co-occurrence results were returned
                for this assessment.
              </p>
            )}

            {/* Previous Medical History */}
            <h3>Previous Medical History</h3>

            <p>
              Previous assessment records available:{' '}
              <strong>
                {medicalHistory.previous_assessment_count ??
                  previousAssessments.length}
              </strong>
            </p>

            {previousAssessments.length > 0 ? (
              previousAssessments.map((item, index) => {
                const historySymptoms = Array.isArray(
                  item.symptoms
                )
                  ? item.symptoms
                  : Array.isArray(item.symptom_names)
                    ? item.symptom_names
                    : []

                const historyRisk =
                  item.severity_level ||
                  item.risk_assessments?.[0]?.severity_level ||
                  item.risk_assessment?.severity_level

                const historyDate =
                  item.created_at ||
                  item.assessment_date ||
                  item.created_on ||
                  item.date

                return (
                  <div
                    className="results-history-item"
                    key={`history-${
                      item.patient_symptom_id ??
                      item.id ??
                      index
                    }`}
                  >
                    <h4>
                      Previous Assessment #
                      {item.patient_symptom_id ??
                        item.id ??
                        index + 1}
                    </h4>

                    <div className="results-assessment-grid">
                      <div>
                        <span>Date</span>
                        <strong>
                          {formatDate(historyDate)}
                        </strong>
                      </div>

                      <div>
                        <span>Duration</span>
                        <strong>
                          {item.duration_days != null
                            ? `${item.duration_days} days`
                            : 'Not available'}
                        </strong>
                      </div>

                      <div>
                        <span>Severity</span>
                        <strong>
                          {historyRisk || 'Not available'}
                        </strong>
                      </div>

                      {item.risk_score != null && (
                        <div>
                          <span>Risk score</span>
                          <strong>{item.risk_score}</strong>
                        </div>
                      )}
                    </div>

                    {historySymptoms.length > 0 ? (
                      <p>
                        <strong>Symptoms:</strong>{' '}
                        {historySymptoms
                          .map((symptom) =>
                            typeof symptom === 'string'
                              ? formatFeature(symptom)
                              : formatFeature(
                                  symptom.symptom ||
                                    symptom.name
                                )
                          )
                          .join(', ')}
                      </p>
                    ) : (
                      <p>
                        Symptom details are not available in
                        this record.
                      </p>
                    )}
                  </div>
                )
              })
            ) : (
              <p>
                No previous assessment records were returned.
              </p>
            )}

            {/* Module 2 Notice */}
            <p className="results-disclaimer">
              {correlationAnalysis?.analysis_notice ||
                symptomCorrelation.notice ||
                'Dataset correlations are statistical associations, not diagnoses or proof of causation.'}
            </p>
          </>
        ) : (
          <p>
            Symptom correlation and medical history are not
            available yet.
          </p>
        )}
      </section>

      {/* Module 5 - Healthcare Recommendations */}
      <section className="results-panel">
        <p className="results-eyebrow">MODULE 5</p>

        <h2>Healthcare Recommendations</h2>

        {recommendationsError ? (
          <p role="alert">{recommendationsError}</p>
        ) : recommendations ? (
          <>
            {healthcareData?.message && (
              <p>{healthcareData.message}</p>
            )}

            {healthcareItems.length > 0 ? (
              <ul>
                {healthcareItems.map((item, index) => (
                  <li key={`healthcare-${index}`}>
                    {displayRecommendation(item)}
                  </li>
                ))}
              </ul>
            ) : (
              <p>
                {healthcareData?.status
                  ? formatStatus(healthcareData.status)
                  : 'No healthcare recommendations returned.'}
              </p>
            )}

            <h3>Preventive Care Suggestions</h3>

            {preventiveData?.message && (
              <p>{preventiveData.message}</p>
            )}

            {preventiveItems.length > 0 ? (
              <ul>
                {preventiveItems.map((item, index) => (
                  <li
                    key={`preventive-${
                      item.recommendation_id ?? index
                    }`}
                  >
                    <strong>
                      {item.condition_name || 'General'}:
                    </strong>{' '}
                    {displayRecommendation(item)}

                    {item.source && (
                      <span>
                        {' '}
                        (Source: {item.source})
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <p>
                No preventive care suggestions returned.
              </p>
            )}

            <h3>Lifestyle Advice</h3>

            {emergencyDetected ? (
              <p role="alert">
                Routine lifestyle advice is suppressed due to
                emergency priority. Please seek immediate medical
                attention or contact local emergency services.
              </p>
            ) : Object.keys(lifestyleCategories).length > 0 ? (
              <div className="lifestyle-grid">
                {Object.entries(lifestyleCategories).map(
                  ([category, items]) => {
                    const lifestyleInfo = {
                      diet_nutrition: {
                        icon: '🥗',
                        title: 'Diet & Nutrition',
                        description:
                          'Healthy food and nutrition habits',
                      },
                      physical_activity: {
                        icon: '🏃',
                        title: 'Physical Activity',
                        description:
                          'Movement and daily activity',
                      },
                      sleep_rest: {
                        icon: '😴',
                        title: 'Sleep & Rest',
                        description:
                          'Healthy sleep and recovery habits',
                      },
                      general_wellness: {
                        icon: '🌿',
                        title: 'General Wellness',
                        description:
                          'Everyday healthy lifestyle habits',
                      },
                    }

                    const info =
                      lifestyleInfo[category] || {
                        icon: '💚',
                        title: category.replaceAll('_', ' '),
                        description: 'Lifestyle suggestions',
                      }

                    const adviceItems = Array.isArray(items)
                      ? items
                      : [items]

                    return (
                      <div
                        className="lifestyle-card"
                        key={category}
                      >
                        <div className="lifestyle-card-heading">
                          <span className="lifestyle-icon">
                            {info.icon}
                          </span>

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
                  }
                )}
              </div>
            ) : (
              <p>Lifestyle advice is not available.</p>
            )}

            {recommendations.medical_disclaimer && (
              <p className="results-disclaimer">
                {recommendations.medical_disclaimer}
              </p>
            )}
          </>
        ) : (
          <p>
            Module 5 recommendations are not available yet.
          </p>
        )}
      </section>

      {/* Patient Information */}
      <section className="results-panel">
        <h2>Patient Information</h2>

        <div className="results-assessment-grid">
          <div>
            <span>Age</span>
            <strong>
              {patient?.age ?? 'Not available'}
            </strong>
          </div>

          <div>
            <span>Gender</span>
            <strong>
              {patient?.gender || 'Not available'}
            </strong>
          </div>

          <div>
            <span>Blood pressure</span>
            <strong>
              {patient?.blood_pressure || 'Not available'}
            </strong>
          </div>

          <div>
            <span>Cholesterol</span>
            <strong>
              {patient?.cholesterol_level || 'Not available'}
            </strong>
          </div>
        </div>

        <div className="results-symptoms">
          <strong>Reported symptoms</strong>

          <div className="results-symptom-list">
            {(patient?.symptoms || []).map(
              (symptom, index) => {
                const formattedSymptom = String(symptom)
                  .trim()
                  .replace(/^./, (char) =>
                    char.toUpperCase()
                  )

                return (
                  <span
                    key={`${formattedSymptom}-${index}`}
                  >
                    {formattedSymptom}
                  </span>
                )
              }
            )}
          </div>
        </div>
      </section>

      {/* Health Report */}
      <section className="results-panel health-report-panel">
        <h2>Health Report</h2>

        {healthReport ? (
          <>
            <p className="health-report-success">
              Your health assessment report has been saved
              successfully.
            </p>

            <p>
              <strong>Report ID:</strong>{' '}
              {healthReport.report_id}
            </p>

            <p>
              <strong>Report title:</strong>{' '}
              {healthReport.report_title}
            </p>

            <button
              className="health-report-download-button"
              onClick={handleDownloadReport}
              disabled={isDownloading}
            >
              {isDownloading
                ? 'Preparing PDF...'
                : 'Download Health Report (PDF)'}
            </button>

            {downloadError && (
              <p className="health-report-error">
                {downloadError}
              </p>
            )}
          </>
        ) : (
          <p className="health-report-error">
            {healthReportError ||
              'Health report is not available.'}
          </p>
        )}
      </section>

      {/* Medical Disclaimer */}
      <p className="results-medical-disclaimer">
        Educational decision-support demonstration only. Model
        predictions and prototype assessment rules are not medical
        diagnoses or validated triage. Do not delay urgent medical
        care while using this application.
      </p>

      <footer className="results-footer">
        © 2026 MedAssist AI | Educational Healthcare Project
      </footer>
    </main>
  )
}

export default PatientResults
