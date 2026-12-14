import RecommendationCard from './RecommendationCard'

function PreventiveCare({ items = [], emergencyPriority = false }) {
  return (
    <section className="tr-section-card" aria-labelledby="tr-preventive-heading">
      <div className="tr-section-header">
        <div>
          <span className="tr-section-eyebrow">RISK REDUCTION</span>
          <h2 id="tr-preventive-heading">Preventive Care Suggestions</h2>
        </div>
        <span className="tr-count-pill">{items.length} items</span>
      </div>

      {items.length > 0 ? (
        <div className="tr-cards-grid">
          {items.map((item, idx) => (
            <RecommendationCard
              key={`prev-${item.recommendation_id ?? 'dyn'}-${idx}`}
              item={item}
              accent="teal"
            />
          ))}
        </div>
      ) : (
        <div className="tr-empty-box">
          {emergencyPriority
            ? 'Routine preventive care suggestions are deferred while urgent evaluation takes priority.'
            : 'No preventive care suggestions matched this assessment.'}
        </div>
      )}
    </section>
  )
}

export default PreventiveCare
