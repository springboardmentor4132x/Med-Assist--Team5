import React, { useState } from 'react';
import { ClipboardList, ArrowRight, X, ChevronUp, Undo2 } from 'lucide-react';

export default function SelectedSymptoms({ selected, onRemove, onClearAll, onReview, onUndo }) {
  const [expanded, setExpanded] = useState(false);
  const count = selected.length;
  return <aside className={'basket panel' + (expanded ? ' expanded' : '')} aria-label="Your selection">
    <div className="basket-heading"><ClipboardList size={22}/><h2>Your selection</h2><span>{count}</span></div>
    <div className="basket-body" id="chosen-symptoms">
      {count ? <>
        <div className="chips">{selected.map(s => <span key={s.id}>
          {s.name}<button type="button" aria-label={'Remove ' + s.name} onClick={() => onRemove(s.id)}>
            <X size={16}/>
          </button>
        </span>)}</div>
        <button type="button" className="clear" onClick={onClearAll}>Clear All</button>
      </> : <div className="empty">
        <ClipboardList size={36} aria-hidden="true"/>
        <strong>No symptoms selected</strong>
        <p>Choose a symptom to add it here.</p>
      </div>}
    </div>
    {onUndo && <button type="button" className="undo" onClick={onUndo}><Undo2 size={16}/>Undo removal</button>}
    {selected.some(s => s.emergency) && <p className="urgent-note">For a medical emergency, seek immediate help.</p>}
    <div className="basket-actions">
      <button type="button" className="expand" aria-expanded={expanded} aria-controls="chosen-symptoms"
        onClick={() => setExpanded(v => !v)}>{count} selected <ChevronUp size={18}/></button>
      <button type="button" className="primary" aria-haspopup="dialog" disabled={!count} onClick={onReview}>
        Review <ArrowRight size={20}/>
      </button>
    </div>
  </aside>;
}
