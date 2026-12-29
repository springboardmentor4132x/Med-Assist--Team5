import React from 'react';
import * as Icons from 'lucide-react';
import { normalize } from './symptomSearch';

export default function SymptomCard({ symptom, query, hint, isSelected, onToggle }) {
  const Icon = Icons[symptom.icon] || Icons.Activity;
  const term = normalize(query);
  const index = term ? symptom.name.toLowerCase().indexOf(term) : -1;
  return <button type="button" className="symptom" data-category={symptom.category}
    aria-pressed={isSelected} onClick={() => onToggle(symptom)}>
    <span className="icon-tile"><Icon size={23} aria-hidden="true"/></span>
    <span className="tick" aria-hidden="true">{isSelected && <Icons.Check size={15} strokeWidth={3}/>}</span>
    <span>{index < 0 ? symptom.name :
      <>{symptom.name.slice(0,index)}<mark>{symptom.name.slice(index,index+term.length)}</mark>{symptom.name.slice(index+term.length)}</>}
      {hint && <small>{hint}</small>}
    </span>
  </button>;
}
