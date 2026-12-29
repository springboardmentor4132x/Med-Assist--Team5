import React, { useState, useCallback } from 'react';
import { LayoutGrid, PersonStanding, AlertTriangle, SearchX, Info } from 'lucide-react';
import Welcome from './Welcome';
import BodyMap from './BodyMap';
import { bodyRegions } from '../data/bodyRegions';
import { searchSymptoms } from './symptomSearch';
import symptomsData from '../data/symptomsData';
import SymptomCard from './SymptomCard';
import SelectedSymptoms from './SelectedSymptoms';
import SearchAndFilter from './SearchAndFilter';
import ConfirmationModal from './ConfirmationModal';
import { ToastContainer, pushToast } from './Toast';

export default function SymptomAnalysis({ onSubmit }) {
  const [selected, setSelected]           = useState([]);
  const [query, setQuery]                 = useState('');
  const [activeCategory, setActiveCategory] = useState('All');
  const [showModal, setShowModal]         = useState(false);
  const showEmergency = selected.some(s => s.emergency);

  const [selectedOnly, setSelectedOnly] = useState(false);
  const [previous, setPrevious] = useState(null);

  const [map, setMap] = useState(false);
  const [region, setRegion] = useState('All');
  const area = bodyRegions.find(r => r.name === region);
  const items = selectedOnly ? selected : symptomsData;
  const filtered = items.filter(s => map
    ? !area || area.ids.includes(s.id)
    : activeCategory === 'All' || s.category === activeCategory);
  const visible = searchSymptoms(filtered, query);

  const removeSymptom = useCallback((id) => {
    const symptom = selected.find(s => s.id === id);
    if (!symptom) return;
    setPrevious(selected);
    setSelected(selected.filter(s => s.id !== id));
    pushToast(`Removed: ${symptom.name}`, 'remove');
  }, [selected]);

  const toggleSymptom = useCallback((symptom) => {
    if (selected.some(s => s.id === symptom.id)) {
      removeSymptom(symptom.id);
      return;
    }
    setPrevious(null);
    setSelected([...selected, symptom]);
    pushToast(`Added: ${symptom.name}`, 'success');
  }, [selected, removeSymptom]);

  function clearAll() {
    if (!selected.length) return;
    setPrevious(selected);
    setSelected([]);
    pushToast('All symptoms cleared', 'remove');
  }

  function undoRemoval() {
    setSelected(previous);
    setPrevious(null);
    pushToast('Selection restored', 'success');
  }

  function resetFilters() {
    setQuery('');
    setSelectedOnly(false);
    setActiveCategory('All');
    setRegion('All');
  }

  function switchView(next) {
    if (next === map) return;
    setMap(next);
    setActiveCategory('All');
    setRegion('All');
  }

  return <>
    <Welcome />
    {showEmergency && <div className="warning" role="alert">
      <AlertTriangle size={24}/>
      <p><strong>Seek immediate medical attention</strong> if you are experiencing severe chest pain,
        difficulty breathing, or any symptom you consider a medical emergency. Do not rely on this tool in an emergency.</p>
    </div>}
    <div className="workspace">
      <section className="catalog panel" aria-label="Symptom catalogue">
        <div className="toolbar">
          <h2>Select symptoms</h2>
          <div role="group" aria-label="Browse symptoms" className="views">
            <button type="button" aria-pressed={!map} onClick={() => switchView(false)}><LayoutGrid size={18}/>Cards</button>
            <button type="button" aria-pressed={map} onClick={() => switchView(true)}><PersonStanding size={19}/>Body map</button>
          </div>
        </div>
        <SearchAndFilter query={query} onQueryChange={setQuery} map={map}
          activeCategory={activeCategory} onCategoryChange={setActiveCategory}/>
        <div className="result-bar">
          <span role="status">{map && area ? area.name + ' · ' : ''}{visible.length} of {symptomsData.length} symptoms</span>
          <label><input type="checkbox" checked={selectedOnly} onChange={e => setSelectedOnly(e.target.checked)}/> Selected only</label>
          {(query || area || activeCategory !== 'All' || selectedOnly) &&
            <button type="button" onClick={resetFilters}>Reset filters</button>}
        </div>
        <div className={map ? 'map-layout' : ''}>
          {map && <BodyMap region={region} choose={name => setRegion(name === region ? 'All' : name)}/>}
          {visible.length ? <div className="grid symptoms">
            {visible.map(({symptom,hint}) => <SymptomCard key={symptom.id} symptom={symptom}
              isSelected={selected.some(s => s.id === symptom.id)} onToggle={toggleSymptom} query={query} hint={hint}/>)}
          </div> : <div className="no-matches">
            <SearchX size={32}/><strong>No matching symptoms</strong>
            <button type="button" onClick={resetFilters}>Show all symptoms</button>
          </div>}
        </div>
      </section>
      <div className="rail">
        <SelectedSymptoms selected={selected} onRemove={removeSymptom} onClearAll={clearAll}
          onUndo={previous ? undoRemoval : null} onReview={() => setShowModal(true)}/>
        <details className="notice"><summary><Info size={17}/>For information only</summary>
          <p>This tool does not replace professional medical advice, diagnosis or treatment.</p>
        </details>
      </div>
    </div>
    {showModal && <ConfirmationModal symptoms={selected} onClose={() => setShowModal(false)} onSubmit={onSubmit}/>}
    <ToastContainer />
  </>;
}
