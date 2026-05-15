import { ReactNode } from 'react';

import { AutoDailyRefresh } from '@/components/layout/AutoDailyRefresh';
import { Sidebar } from '@/components/layout/Sidebar';
import { ThemeToggle } from '@/components/layout/ThemeToggle';

export function AppShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
}) {
  return (
    <div className="app-shell">
      <a href="#contenido-principal" className="skip-link">
        Saltar al contenido principal
      </a>
      <AutoDailyRefresh />
      <Sidebar />
      <main id="contenido-principal" className="main-area" tabIndex={-1}>
        <header className="topbar">
          <div className="topbar-copy">
            <p className="topbar-eyebrow">Plataforma híbrida personal</p>
            <h1 className="topbar-title">{title}</h1>
            <p className="topbar-subtitle">{subtitle}</p>
          </div>
          <ThemeToggle />
        </header>
        <section className="page-content" aria-label={`Contenido de ${title}`}>
          {children}
        </section>
      </main>
    </div>
  );
}
