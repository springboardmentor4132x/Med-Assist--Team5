import React from 'react';
import { bodyRegions } from '../data/bodyRegions';

export default function BodyMap({ region, choose }) {
  return <section className="anatomy" aria-label="Filter by body region">
    <div className="map-options">
      {['All', 'General'].map(name => <button key={name} type="button"
        aria-pressed={region === name} onClick={() => choose(name)}>
        {name === 'All' ? 'All regions' : 'General'}
      </button>)}
    </div>
    <div className="figure">
      <svg viewBox="0 0 320 440" aria-hidden="true">
        <ellipse cx="160" cy="425" rx="72" ry="7" fill="currentColor" opacity=".1"/>
        <g stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round">
          <path fill="var(--body-fill)" d="M146 61Q148 81 136 84L110 92Q97 97 96 118L90 155L77 208L68 228L66 247Q68 252 72 245L77 234L76 255Q80 262 85 253L93 231L94 214L114 164L120 135L128 171L117 218Q112 245 122 279L125 312Q119 330 128 361L134 394L121 414Q116 425 145 419L150 414L149 392L153 350L152 311L160 242L168 311L167 350L171 392L170 414L175 419Q204 425 199 414L186 394L192 361Q201 330 195 312L198 279Q208 245 203 218L192 171L200 135L206 164L226 214L227 231L235 253Q240 262 244 255L243 234L248 245Q252 252 254 247L252 228L243 208L230 155L224 118Q223 97 210 92L184 84Q172 81 174 61Z"/>
          <path fill="var(--body-fill)" d="M134 41C128 -3 192 -3 186 41L188 42L184 54L181 54Q160 92 139 54L136 54L132 42Z"/>
          <path opacity=".45" fill="none" d="M116 100Q140 94 160 107Q180 94 204 100M121 135Q140 145 160 137Q180 145 199 135M160 108V152M119 208L160 234L201 208M126 309Q138 318 151 309M169 309Q182 318 194 309"/>
        </g>
      </svg>
      {bodyRegions.filter(r => r.side).map(r => (
        <button key={r.name} type="button" className={'pin ' + r.side}
          style={{top: (r.y / 440 * 100) + '%', width: ((r.side === 'left' ? r.x : 320-r.x) / 320 * 100) + '%'}}
          aria-pressed={region === r.name} onClick={() => choose(r.name)}>
          <span>{r.name}</span><i/><b/>
        </button>
      ))}
    </div>
    <p>Choose a region to narrow the list. Use General for whole-body symptoms.</p>
  </section>;
}
