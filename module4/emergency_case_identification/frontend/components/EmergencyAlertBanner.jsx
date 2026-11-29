import './EmergencyCheck.css'

/**
 * Reusable Emergency Case Identification result banner.
 * Displays submitted symptoms, prominent red urgent alerts when matched,
 * or a neutral informational screening result without false safety guarantees.
 */
export default function EmergencyAlertBanner({ result, compact = false }) {
  if (!result) {
    return null
  }

  const isUrgent = Boolean(result.emergency_detected)
  const submitted = Array.isArray(result.submitted_symptoms)
    ? result.submitted_symptoms
    : []
  const matched = Array.isArray(result.matched_symptoms)
    ? result.matched_symptoms
    : []
  const matchedRules = Array.isArray(result.matched_rules)
    ? result.matched_rules
    : []

  return (
    <section
      className={`emergency-result-banner ${
        isUrgent ? 'emergency-alert-urgent' : 'emergency-result-neutral'
      } ${compact ? 'emergency-result-compact' : ''}`}
      role={isUrgent ? 'alert' : 'status'}
      aria-live="assertive"
    >
      <div className="emergency-banner-header">
        <div className="emergency-banner-title-group">
          <span className="emergency-banner-icon" aria-hidden="true">
            {isUrgent ? '🚨' : 'ℹ️'}
          </span>
          <div>
            <span
              className={`emergency-level-badge ${
                isUrgent ? 'badge-urgent' : 'badge-neutral'
              }`}
            >
              {isUrgent ? 'URGENT EMERGENCY ALERT' : 'SCREENING RESULT: NONE MATCHED'}
            </span>
            <h3>
              {isUrgent
                ? 'Immediate Medical Attention Recommended'
                : 'No Predefined Emergency Warning Symptoms Identified'}
            </h3>
          </div>
        </div>

        {result.assessment_id && (
          <span className="emergency-assessment-meta">
            Assessment #{result.assessment_id}
          </span>
        )}
      </div>

      <p className="emergency-primary-message">{result.message}</p>

      {isUrgent && (
        <div className="emergency-action-box">
          <strong>What to do right now:</strong> Call your local emergency
          services (such as 911 / 112) or go to the nearest emergency department
          immediately. <strong>Do not delay urgent medical care</strong> while
          using this application.
        </div>
      )}

      <div className="emergency-details-grid">
        <div className="emergency-detail-block">
          <span className="emergency-detail-label">Submitted Symptoms</span>
          <div className="emergency-chip-list">
            {submitted.map((symptom) => {
              const isMatched = matched.includes(symptom)
              return (
                <span
                  key={symptom}
                  className={`emergency-chip ${
                    isMatched ? 'chip-matched' : 'chip-submitted'
                  }`}
                >
                  {symptom}
                </span>
              )
            })}
          </div>
        </div>

        {isUrgent && (
          <div className="emergency-detail-block">
            <span className="emergency-detail-label">
              Matched Emergency Warning Symptoms ({matched.length})
            </span>
            <div className="emergency-chip-list">
              {matched.map((symptom) => (
                <span key={symptom} className="emergency-chip chip-urgent">
                  ⚠ {symptom}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {isUrgent && matchedRules.length > 0 && (
        <div className="emergency-rules-hit">
          <span className="emergency-detail-label">
            Triggered Clinical Warning Rules
          </span>
          <ul>
            {matchedRules.map((rule) => (
              <li key={`${rule.rule_id}-${rule.matched_input}`}>
                <strong>
                  [{rule.rule_id}] {rule.warning_symptom}
                </strong>{' '}
                ({rule.category}) — matched &ldquo;{rule.matched_input}&rdquo;
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="emergency-safety-footnote">
        <strong>Medical Safety Notice:</strong>{' '}
        {result.safety_notice ||
          'Do not delay urgent medical care while using this system. This screening check does not provide a medical diagnosis or prescribe treatments.'}
      </p>
    </section>
  )
}
