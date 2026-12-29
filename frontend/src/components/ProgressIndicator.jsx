import React from 'react';
import { Check } from 'lucide-react';

export default function ProgressIndicator({ reviewing = false }) {
  return <ol aria-label="Assessment progress" className="progress">
    <li aria-current={reviewing ? undefined : 'step'}>
      <span>{reviewing ? <Check size={15}/> : 1}</span>Symptoms
    </li>
    <li aria-current={reviewing ? 'step' : undefined}><span>2</span>Review</li>
  </ol>;
}
