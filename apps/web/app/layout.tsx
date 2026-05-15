import './globals.css';

import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Garmin4U',
  description: 'Plataforma personal de analítica deportiva híbrida y coaching con IA.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es" data-theme="dark">
      <body>{children}</body>
    </html>
  );
}
