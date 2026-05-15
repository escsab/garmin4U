'use client';

import { useEffect, useState } from 'react';

export function ThemeToggle() {
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');

  useEffect(() => {
    const root = document.documentElement;
    const saved = localStorage.getItem('garmin4u-theme');
    const initial = saved === 'light' ? 'light' : 'dark';
    root.setAttribute('data-theme', initial);
    setTheme(initial);
  }, []);

  function toggle() {
    const root = document.documentElement;
    const next = theme === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    localStorage.setItem('garmin4u-theme', next);
    setTheme(next);
  }

  return (
    <button className="theme-toggle" onClick={toggle} type="button">
      {theme === 'dark' ? 'Cambiar a claro' : 'Cambiar a oscuro'}
    </button>
  );
}
