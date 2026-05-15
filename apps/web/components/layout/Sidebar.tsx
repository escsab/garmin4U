'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import clsx from 'clsx';

const links = [
  { href: '/today', label: 'Hoy', description: 'Estado diario' },
  { href: '/health', label: 'Salud / Recuperación', description: 'Sueño, HRV, estrés' },
  { href: '/running', label: 'Running', description: 'Carga, ritmo, volumen' },
  { href: '/strength', label: 'Fuerza', description: 'Volumen y progresión' },
  { href: '/correlations', label: 'Correlaciones', description: 'Relaciones útiles' },
  { href: '/timeline', label: 'Historial', description: 'Bitácora unificada' },
  { href: '/coach', label: 'Coach y plan', description: 'Recomendaciones IA' },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="sidebar" aria-label="Navegación principal">
      <div className="brand">
        <div className="brand-title">Garmin4U</div>
        <div className="brand-subtitle">Inteligencia de rendimiento híbrido</div>
      </div>

      <nav aria-label="Secciones del portal">
        <ul className="nav-list">
          {links.map((link) => (
            <li key={link.href}>
              <Link
                className={clsx('nav-item', pathname === link.href && 'active')}
                href={link.href}
                aria-current={pathname === link.href ? 'page' : undefined}
              >
                <span className="nav-item-title">{link.label}</span>
                <span className="nav-item-meta">{link.description}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      <div className="sidebar-foot" aria-label="Fuentes de datos">
        <div className="kpi-label">Fuentes activas</div>
        <p>Garmin Connect + fuerza importada/manual + métricas derivadas.</p>
      </div>
    </aside>
  );
}
