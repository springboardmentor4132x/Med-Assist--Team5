import './PreventiveCarePanel.css'

/**
 * Module 5 - Component 2: Preventive Care Suggestions UI.
 * Strictly limited to Preventive Care Suggestions. Does not include
 * Healthcare Recommendations, Lifestyle Advice, or Follow-up Guidance.
 */
export default function PreventiveCarePanel({
  data,
  loading = false,
  error = '',
  patients = [],
  onSelectAssessment = null,
}) {
  const suggestions = Array.isArray(data?.suggestions) ? data.suggestions : []
  const concerns = Array.isArray(data?.identified_concerns)
    ? data.identified_concerns
    : []
  const unmapped = Array.isArray(data?.unmapped_conditions)
    ? data.unmapped_conditions
    : []

  return (
    <section
      className="preventive-care-section"
      aria-labelledby="preventive-care-heading"
    >
      <div className="preventive-care-header">
        <div>
          <span className="preventive-eyebrow">
            MODULE 5 • PREVENTIVE CARE SUGGESTIONS
          </span>
          <h2 id="preventive-care-heading">Preventive Care Suggestions</h2>
          <p className="preventive-subtitle">
            Evidence-referenced educational preventive guidance tailored to your
            available assessment context.
          </p>
        </div>

        {data?.assessment_id && (
          <span className="preventive-assessment-badge">
            Assessment #{data.assessment_id}
          </span>
        )}
      </div>

      {onSelectAssessment && Array.isArray(patients) && patients.length > 0 && (
        <div className="preventive-assessment-picker">
          <label htmlFor="preventive-assessment-select">
            Generate or load preventive care for saved record:
          </label>
          <select
            id="preventive-assessment-select"
            defaultValue=""
            onChange={(e) => {
              const selectedId = Number(e.target.value)
              if (selectedId) {
                onSelectAssessment(selectedId)
              }
            }}
            disabled={loading}
          >
            <option value="">-- Select a Patient Record --</option>
            {patients.map((patient) => (
              <option key={patient.id} value={patient.id}>
                Record #{patient.id} ({Array.isArray(patient.symptoms) ? patient.symptoms.join(', ') : patient.symptoms})
              </option>
            ))}
          </select>
        </div>
      )}

      {loading && (
        <div className="preventive-state-box preventive-loading" role="status">
          <div className="preventive-spinner" aria-hidden="true" />
          <p>Evaluating preventive care knowledge base rules...</p>
        </div>
      )}

      {!loading && error && (
        <div className="preventive-state-box preventive-error" role="alert">
          <strong>Unable to load Preventive Care Suggestions:</strong> {error}
        </div>
      )}

      {!loading && !error && !data && (
        <div className="preventive-state-box preventive-empty">
          <h3>No Preventive Care Suggestions Yet</h3>
          <p>
            Submit your symptoms in the Assessment form or select an existing
            patient record above to view relevant preventive care suggestions.
          </p>
        </div>
      )}

      {!loading && !error && data && (
        <>
          {data.emergency_priority && (
            <div className="preventive-emergency-priority" role="alert">
              <strong>🚨 Immediate Medical Attention Priority:</strong>{' '}
              {data.emergency_warning}
              {Array.isArray(data.matched_emergency_symptoms) &&
                data.matched_emergency_symptoms.length > 0 && (
                  <p className="preventive-matched-emergency">
                    Matched emergency symptom(s):{' '}
                    {data.matched_emergency_symptoms.join(', ')}
                  </p>
                )}
            </div>
          )}

          {data.prediction_uncertain && data.uncertainty_notice && (
            <div className="preventive-uncertainty-banner" role="note">
              <strong>Screening Uncertainty Notice:</strong>{' '}
              {data.uncertainty_notice}
            </div>
          )}

          {concerns.length > 0 && (
            <div className="preventive-concerns-row">
              <span className="preventive-concerns-label">
                Identified Health Concern(s):
              </span>
              <div className="preventive-concern-chips">
                {concerns.map((concern) => (
                  <span key={concern} className="preventive-concern-chip">
                    {concern}
                  </span>
                ))}
              </div>
            </div>
          )}

          {unmapped.length > 0 && (
            <div className="preventive-unmapped-note">
              <strong>Unmapped Condition Note:</strong> No verified preventive
              care rule is mapped in the knowledge base for{' '}
              {unmapped.join(', ')}. Consult a qualified healthcare professional
              for guidance specific to those conditions.
            </div>
          )}

          {!data.emergency_priority && suggestions.length === 0 && (
            <div className="preventive-state-box preventive-empty">
              <h3>No Personalized Preventive Suggestions Generated</h3>
              <p>{data.message}</p>
            </div>
          )}

          {suggestions.length > 0 && (
            <div className="preventive-cards-grid">
              {suggestions.map((item) => (
                <article
                  key={item.recommendation_id}
                  className="preventive-card"
                >
                  <div className="preventive-card-top">
                    <span className="preventive-card-condition">
                      {item.condition_name}
                    </span>
                    <span className="preventive-card-id">
                      Rule #{item.recommendation_id}
                    </span>
                  </div>

                  <p className="preventive-card-text">
                    {item.recommendation_text}
                  </p>

                  <div className="preventive-card-reason">
                    <strong>Why this is relevant:</strong>{' '}
                    {item.relevance_reason}
                  </div>

                  <div className="preventive-card-source">
                    <strong>Reference Source:</strong> {item.source}
                  </div>
                </article>
              ))}
            </div>
          )}

          <p className="preventive-disclaimer">
            <strong>Medical Disclaimer:</strong> {data.medical_disclaimer}
          </p>
        </>
      )}
    </section>
  )
}
