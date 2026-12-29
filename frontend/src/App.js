import React from 'react';
import Header from './components/Header';
import SymptomAnalysis from './components/SymptomAnalysis';

export default function App() {
  return <>
    <Header />
    <main className="shell"><SymptomAnalysis /></main>
  </>;
}
