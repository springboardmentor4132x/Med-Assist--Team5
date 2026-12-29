import React, { useRef } from 'react';
import { Search, X } from 'lucide-react';
import data from '../data/symptomsData';

const categories = ['All', 'General', 'Respiratory', 'Digestive', 'Pain', 'Skin', 'Other'];

export default function SearchAndFilter({ query, onQueryChange, activeCategory, onCategoryChange, map }) {
  const input = useRef(null);
  return <>
    <div className="finder">
      <Search size={22} aria-hidden="true"/>
      <input type="text" ref={input} aria-label="Search symptoms" value={query}
        placeholder="Search symptoms or keywords…"
        onKeyDown={e => { if (e.key === 'Escape') onQueryChange(''); }}
        onChange={e => onQueryChange(e.target.value)}/>
      {query && <button type="button" aria-label="Clear search" onClick={() => {
        onQueryChange(''); input.current.focus();
      }}><X size={20}/></button>}
    </div>
    {!map && <div className="filters" role="group" aria-label="Categories">
      {categories.map(cat => <button type="button" key={cat} aria-pressed={activeCategory === cat}
        onClick={() => onCategoryChange(cat)}>
        {cat}<span>{cat === 'All' ? data.length : data.filter(s => s.category === cat).length}</span>
      </button>)}
    </div>}
  </>;
}
