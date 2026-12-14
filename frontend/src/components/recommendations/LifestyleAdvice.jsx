import RecommendationCard from './RecommendationCard'

const LIFESTYLE_SUBSECTIONS = [
  {
    key: 'diet',
    fallbackKey: 'diet_nutrition',
    title: 'Diet and Nutrition',
    subtitle: 'Hydration and balanced nutritional habits',
    icon: '🥗',
  },
  {
    key: 'physical_activity',
    fallbackKey: 'physical_activity',
    title: 'Physical Activity',
    subtitle: 'Safe movement paced to symptom status',
    icon: '🏃',
  },
  {
    key: 'sleep',
    fallbackKey: 'sleep_rest',
    title: 'Sleep and Rest',
    subtitle: 'Restorative rest and recovery hygiene',
    icon: '😴',
  },
  {
    key: 'general_wellness',
    fallbackKey: 'general_wellness',
    title: 'General Wellness',
    subtitle: 'Daily habits and stress management',
    icon: '🌿',
  },
]

function LifestyleAdvice({ lifestyle = {}, riskLevel = 'Low', emergencyDetected = false }) {
  const isSuppressed = riskLevel === 'High' || emergencyDetected

  return (
    <section className="tr-section-card" aria-labelledby="tr-lifestyle-heading">
      <div className="tr-section-header">
        <div>
          <span className="tr-section-eyebrow">DAILY HABITS</span>
          <h2 id="tr-lifestyle-heading">Lifestyle Advice</h2>
        </div>
      </div>

      {isSuppressed ? (
        <div className="tr-inline-alert tr-inline-alert-danger" role="alert">
          <strong>Routine Lifestyle Suggestions Withheld:</strong> Due to high-risk or emergency
          indicators, routine diet and exercise advice is withheld so urgent medical evaluation
          warnings remain clear. Please seek prompt medical attention.
        </div>
      ) : (
        <div className="tr-lifestyle-sections">
          {LIFESTYLE_SUBSECTIONS.map((sub) => {
            const items = lifestyle?.[sub.key] || lifestyle?.[sub.fallbackKey] || []
            return (
              <div className="tr-lifestyle-group" key={sub.key}>
                <div className="tr-lifestyle-group-header">
                  <span className="tr-lifestyle-icon" aria-hidden="true">
                    {sub.icon}
                  </span>
                  <div>
                    <h3>{sub.title}</h3>
                    <p>{sub.subtitle}</p>
                  </div>
                </div>

                {items.length > 0 ? (
                  <div className="tr-cards-grid">
                    {items.map((item, idx) => (
                      <RecommendationCard
                        key={`ls-${sub.key}-${item.recommendation_id ?? 'dyn'}-${idx}`}
                        item={item}
                        accent="green"
                      />
                    ))}
                  </div>
                ) : (
                  <div className="tr-empty-box">
                    No {sub.title.toLowerCase()} guidance for this assessment.
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}

export default LifestyleAdvice
