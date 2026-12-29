import React from 'react';
import ProgressIndicator from './ProgressIndicator';

export default function Welcome() {
  return <section className="welcome">
    <div>
      <ProgressIndicator />
      <h1>How are you feeling today?</h1>
      <p>Select your symptoms from the cards or explore the body map.</p>
    </div>
    <svg className="hero-art" viewBox="0 0 350 184" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id="pulse" x1="0" y1="0" x2="1" y2="1">
          <stop stopColor="#43d4bc"/><stop offset=".57" stopColor="#0caa9f"/><stop offset="1" stopColor="#087b86"/>
        </linearGradient>
      </defs>
      {[68,91,116,144].map(r=><circle key={r} cx="181" cy="92" r={r}
        stroke="currentColor" opacity=".24" strokeDasharray={r===116?'4 6':undefined}/>)}
      <circle cx="181" cy="92" r="76" fill="currentColor" opacity=".09"/>
      <path d="M181 151C164 137 112 102 112 69C112 30 159 20 181 51C203 20 250 30 250 69C250 102 198 137 181 151Z" fill="url(#pulse)"/>
      <path d="M41 89H153L164 72L175 111L188 61L199 96L208 89H320" stroke="currentColor" strokeWidth="3" opacity=".6"/>
      <path d="M120 89H153L164 72L175 111L188 61L199 96L208 89H242" stroke="white" strokeWidth="5" strokeLinejoin="round" strokeLinecap="round"/>
      <path d="M65 39h16m-8-8v16m199 85h13m-6.5-6.5v13" stroke="currentColor" strokeLinecap="round" strokeWidth="5"/>
      <circle cx="270" cy="39" r="6" fill="#ffb968"/><circle cx="92" cy="136" r="5" fill="currentColor"/>
    </svg>
  </section>;
}
