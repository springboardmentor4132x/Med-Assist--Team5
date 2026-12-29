const aliases = {
  Fever: ['high temperature'],
  Fatigue: ['tiredness', 'tired'],
  Insomnia: ['sleeplessness', 'trouble sleeping'],
  'Sore Throat': ['throat pain'],
  'Stomach Pain': ['stomach ache', 'stomachache'],
};

export const normalize = text => text.trim().toLowerCase().replace(/\s+/g, ' ');

// Limit suggestions to one insertion, deletion or substitution.
function oneEdit(a, b) {
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  return a.slice(i + Number(a.length >= b.length)) ===
         b.slice(i + Number(b.length >= a.length));
}

export function searchSymptoms(items, query) {
  const q = normalize(query);
  const hits = [];
  const suggestions = [];
  for (const symptom of items) {
    const name = normalize(symptom.name);
    const alternatives = aliases[symptom.name] || [];
    const alias = alternatives.find(term => term.includes(q));
    if (name.includes(q)) {
      hits.push({ symptom });
    } else if (alias) {
      hits.push({ symptom, hint: 'Also called ' + alias });
    } else if (q.length >= 4 && [name, ...alternatives].some(term => oneEdit(q, term))) {
      suggestions.push({ symptom, hint: 'Possible spelling match' });
    }
  }
  return hits.length ? hits : suggestions;
}
