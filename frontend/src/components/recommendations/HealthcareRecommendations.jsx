import RecommendationCard from './RecommendationCard'

function HealthcareRecommendations({ items = [], isUncertain = false, emergencyPriority = false }) {
  return (
    <section className="tr-section-card" aria-labelledby="tr-healthcare-heading">
      <div className="tr-section-header">
        <div>
          <span className="tr-section-eyebrow">CARE GUIDANCE</span>
          <h2 id="tr-healthcare-heading">Healthcare Recommendations</h2>
        </div>
        <span className="tr-count-pill">{items.length} items</span>
      </div>

      {emergencyPriority && (
        <div className="tr-inline-alert tr-inline-alert-danger" role="alert">
          Automated healthcare recommendations are not sufficient for high-risk or urgent
          assessments. Prioritize immediate professional medical evaluation.
        </div>
      )}

      {isUncertain && !emergencyPriority && (
        <div className="tr-inline-alert tr-inline-alert-warn">
          Prediction confidence is uncertain or unconfirmed. General supportive guidance is shown
          below; please consult a healthcare professional for evaluation.
        </div>
      )}

      {items.length > 0 ? (
        <div className="tr-cards-grid">
          {items.map((item, idx) => (
            <RecommendationCard
              key={`hc-${item.recommendation_id ?? 'dyn'}-${idx}`}
              item={item}
              accent={emergencyPriority ? 'red' : 'blue'}
            />
          ))}
        </div>
      ) : (
        <div className="tr-empty-box">
          No specific healthcare recommendations were returned for this assessment.
        </div>
      )}
    </section>
  )
}

export default HealthcareRecommendations
