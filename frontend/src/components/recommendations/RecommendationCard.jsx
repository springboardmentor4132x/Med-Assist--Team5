function RecommendationCard({ item, accent = 'blue' }) {
  if (!item) return null

  const title = item.title || item.condition_name || 'Healthcare Guidance'
  const text = item.recommendation_text || item.recommendation || item.advice || ''
  const reason = item.relevance_reason || item.reason
  const source = item.source
  const sourceUrl = item.source_url
  const recId = item.recommendation_id
  const timeframe = item.timeframe
  const priority = item.priority

  return (
    <article className={`tr-rec-card tr-rec-accent-${accent}`}>
      <div className="tr-rec-card-top">
        <h4>{title}</h4>
        <div className="tr-rec-badges">
          {priority && (
            <span className={`tr-badge tr-badge-${priority.toLowerCase()}`}>
              {priority}
            </span>
          )}
          {recId != null && (
            <span className="tr-badge tr-badge-id" title="Knowledge Base ID">
              KB #{recId}
            </span>
          )}
        </div>
      </div>

      <p className="tr-rec-text">{text}</p>

      {timeframe && (
        <p className="tr-rec-meta">
          <strong>Timeframe:</strong> {timeframe}
        </p>
      )}

      {reason && (
        <p className="tr-rec-meta">
          <strong>Clinical rationale:</strong> {reason}
        </p>
      )}

      {source && (
        <p className="tr-rec-source">
          <strong>Source:</strong>{' '}
          {sourceUrl ? (
            <a href={sourceUrl} target="_blank" rel="noreferrer">
              {source}
            </a>
          ) : (
            source
          )}
        </p>
      )}
    </article>
  )
}

export default RecommendationCard
