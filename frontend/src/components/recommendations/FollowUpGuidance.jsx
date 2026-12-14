import RecommendationCard from './RecommendationCard'

function FollowUpGuidance({
  items = [],
  summary = null,
  riskLevel = 'Low',
  emergencyDetected = false,
}) {
  const isUrgent = riskLevel === 'High' || emergencyDetected

  return (
    <section
      className={`tr-section-card ${isUrgent ? 'tr-section-urgent' : ''}`}
      aria-labelledby="tr-followup-heading"
    >
      <div className="tr-section-header">
        <div>
          <span className="tr-section-eyebrow">NEXT STEPS</span>
          <h2 id="tr-followup-heading">Follow-up Guidance</h2>
        </div>
        {summary?.priority && (
          <span className={`tr-badge tr-badge-${summary.priority.toLowerCase()}`}>
            Priority: {summary.priority}
          </span>
        )}
      </div>

      {summary?.timeframe && (
        <div
          className={`tr-followup-banner ${
            isUrgent ? 'tr-inline-alert-danger' : 'tr-inline-alert-info'
          }`}
        >
          <strong>Recommended Action Window:</strong> {summary.timeframe}
        </div>
      )}

      {items.length > 0 ? (
        <div className="tr-cards-grid">
          {items.map((item, idx) => (
            <RecommendationCard
              key={`fu-${item.recommendation_id ?? 'dyn'}-${idx}`}
              item={item}
              accent={isUrgent ? 'red' : 'indigo'}
            />
          ))}
        </div>
      ) : (
        <div className="tr-empty-box">
          Monitor your symptoms and consult a qualified healthcare professional if symptoms persist
          or worsen.
        </div>
      )}
    </section>
  )
}

export default FollowUpGuidance
