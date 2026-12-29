import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import symptoms from '../data/symptomsData';
import { searchSymptoms } from './symptomSearch';
import SymptomAnalysis from './SymptomAnalysis';

test.each([
  [' Tiredness ', 'Fatigue'], ['HIGH   temperature', 'Fever'],
  ['fevr', 'Fever'], ['headach', 'Headache'], ['feverr', 'Fever'],
  ['fever', 'Fever'], ['sleeplessness', 'Insomnia'], ['fevar', 'Fever'],
])('search %s preserves the original object', (query, name) => {
  expect(searchSymptoms(symptoms, query)[0].symptom).toBe(symptoms.find(s => s.name === name));
});

test('empty, unrelated and partial searches', () => {
  expect(searchSymptoms(symptoms, '')).toHaveLength(25);
  expect(searchSymptoms(symptoms, 'xyz')).toHaveLength(0);
  expect(searchSymptoms(symptoms, 'breath')).toHaveLength(2);
});

test('suggestions require selection, filters preserve it and undo restores it', () => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  const host = document.createElement('div');
  document.body.appendChild(host);
  const root = createRoot(host);
  const click = el => act(() => { el.click(); });
  const button = label => [...host.querySelectorAll('button')].find(b => b.textContent.trim() === label);
  try {
    act(() => root.render(<SymptomAnalysis />));
    const input = host.querySelector('input[type=text]');
    act(() => {
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(input, 'fevr');
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
    const card = host.querySelector('.grid button');
    expect(card.textContent).toContain('Possible spelling match');
    expect(card.getAttribute('aria-pressed')).toBe('false');
    click(card);
    click(button('Reset filters'));
    click(button('Cough'));
    click(host.querySelector('input[type=checkbox]'));
    const count = () => host.querySelectorAll('.grid button').length;
    expect(count()).toBe(2);
    click(button('Cough'));
    expect(count()).toBe(1);
    click(button('Undo removal'));
    expect(count()).toBe(2);
    click(button('Clear All'));
    expect(count()).toBe(0);
    click(button('Undo removal'));
    expect(count()).toBe(2);
  } finally {
    act(() => root.unmount());
    host.remove();
    delete global.IS_REACT_ACT_ENVIRONMENT;
  }
});

test('all map shortcuts reference valid catalogue entries and cover every symptom', () => {
  const { bodyRegions } = require('../data/bodyRegions');
  expect(new Set(bodyRegions.flatMap(area => area.ids))).toEqual(new Set(symptoms.map(s => s.id)));
});
