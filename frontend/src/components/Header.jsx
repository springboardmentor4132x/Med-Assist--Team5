import React from 'react';
import { HeartPulse, Moon, Sun } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

export default function Header() {
  const { isDark, toggle } = useTheme();
  return <header className="mast">
    <div className="shell mast-inner">
      <div className="brand"><span><HeartPulse size={28} /></span>MediAssist <b>AI</b></div>
      <button className="theme" type="button" onClick={toggle}
        aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}>
        {isDark ? <Sun size={20}/> : <Moon size={20}/>}
        <span>{isDark ? 'Light mode' : 'Dark mode'}</span>
      </button>
    </div>
  </header>;
}
