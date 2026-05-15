import { AppShell } from '@/components/layout/AppShell';
import { DateRangeControls } from '@/components/dashboards/DateRangeControls';
import { Card } from '@/components/ui/Card';
import { getTimeline } from '@/lib/api';

async function loadData(startDate?: string, endDate?: string) {
  try {
    return await getTimeline(startDate, endDate);
  } catch {
    return { events: [] };
  }
}

const typeMap: Record<string, string> = {
  activity: 'actividad',
  sync: 'sincronización',
  health: 'salud',
  insight: 'hallazgo',
  recommendation: 'recomendación',
  strength: 'fuerza',
};

const titleMap: Record<string, string> = {
  'Recovery debt warning': 'Aviso de deuda de recuperación',
  'Resting HR drift': 'Deriva de FC en reposo',
  'Load spike risk': 'Riesgo por pico de carga',
  'High training monotony': 'Monotonía de entrenamiento alta',
  'Garmin sync completed': 'Sincronización Garmin completada',
  'Daily coaching recommendation': 'Recomendación diaria del coach',
  'Notable health signal': 'Señal de salud destacable',
};

const tagMap: Record<string, string> = {
  sync: 'sincronización',
  garmin: 'garmin',
  health: 'salud',
  recovery: 'recuperación',
  recommendation: 'recomendación',
  insight: 'hallazgo',
  warning: 'alerta',
  risk: 'riesgo',
  coach: 'coach',
  running: 'carrera',
  walking: 'caminata',
  cycling: 'ciclismo',
  swimming: 'natación',
  strength_training: 'fuerza',
  strength: 'fuerza',
  'garmin-activity': 'actividad garmin',
  mixed: 'mixto',
};

const exactDescriptionMap: Record<string, string> = {
  'Today:': 'Hoy:',
  'Tomorrow:': 'Mañana:',
};

const containsDescriptionMap: Array<[string, string]> = [
  ['The acute/chronic ratio is', 'El ratio agudo/crónico es'],
  ['which indicates increased fatigue/injury risk.', 'lo que indica mayor riesgo de fatiga y lesión.'],
  ['The average sleep over the last 7 days is', 'El sueño medio de los últimos 7 días es'],
  ['below the target for adaptation.', 'por debajo del objetivo para adaptarte bien.'],
  ['Resting HR has risen', 'La FC en reposo sube'],
  ['vs the prior week.', 'vs la semana previa.'],
  ['Consider deload or sleep focus.', 'Considera descarga o foco en sueño.'],
  ['Weekly monotony is', 'La monotonía semanal es'],
  ['Add variation or reduce total stress to prevent injury.', 'Añade variación o reduce estrés total para prevenir lesiones.'],
  ['running - ', 'carrera - '],
  ['walking - ', 'caminata - '],
  ['cycling - ', 'ciclismo - '],
  ['swimming - ', 'natación - '],
  ['strength_training - ', 'fuerza - '],
];

function localizeDescription(description: string | null): string | null {
  if (!description) return null;
  if (exactDescriptionMap[description]) return exactDescriptionMap[description];

  let localized = description;
  for (const [from, to] of containsDescriptionMap) {
    localized = localized.replace(from, to);
  }
  return localized;
}

function localizeActivityTitle(rawTitle: string, tags: string[]): string {
  const normalized = rawTitle.trim().toLowerCase();
  const modalityTag = tags.find((tag) =>
    ['running', 'walking', 'cycling', 'swimming', 'strength_training'].includes(tag),
  );
  const modalityMap: Record<string, string> = {
    running: 'carrera',
    walking: 'caminata',
    cycling: 'ciclismo',
    swimming: 'natación',
    strength_training: 'fuerza',
  };
  const modality = modalityTag ? modalityMap[modalityTag] : null;

  const genericNames = [
    'morning run',
    'afternoon run',
    'evening run',
    'treadmill run',
    'run',
    'morning walk',
    'afternoon walk',
    'evening walk',
    'walk',
    'cycling',
    'ride',
    'swim',
    'strength',
    'strength training',
  ];
  if (modality && genericNames.includes(normalized)) {
    return `Sesión de ${modality}`;
  }

  return rawTitle;
}

function localizeStrengthTitle(rawTitle: string): string {
  if (rawTitle.toLowerCase().startsWith('strength session:')) {
    const focus = rawTitle.split(':')[1]?.trim() || 'mixto';
    return `Sesión de fuerza (${focus})`;
  }
  return rawTitle;
}

export default async function TimelinePage({
  searchParams,
}: {
  searchParams: Promise<{ start_date?: string; end_date?: string }>;
}) {
  const params = await searchParams;
  const data = await loadData(params.start_date, params.end_date);

  return (
    <AppShell title="Línea de tiempo unificada" subtitle="Actividades, fuerza, sincronizaciones y hallazgos relevantes">
      <DateRangeControls />
      <Card title="Bitácora">
        <div className="timeline">
          {data.events.length === 0 ? <div className="timeline-item">Aún no hay eventos en el timeline.</div> : null}
          {data.events.map((event) => (
            <article key={event.id} className="timeline-item">
              <div className="timeline-item-meta">
                {new Date(event.timestamp).toLocaleString('es-ES')} - {typeMap[event.type] || event.type}
              </div>
              <strong>
                {event.type === 'activity'
                  ? localizeActivityTitle(event.title, event.tags)
                  : event.type === 'strength'
                    ? localizeStrengthTitle(event.title)
                    : titleMap[event.title] || event.title}
              </strong>
              {event.description ? (
                <p style={{ margin: '6px 0 0' }}>{localizeDescription(event.description)}</p>
              ) : null}
              {event.tags.length > 0 ? (
                <div style={{ marginTop: 8, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                  {event.tags.map((tag, index) => (
                    <span key={`tag-${event.id}-${index}-${tag}`} className="badge neutral">
                      {tagMap[tag] || tag}
                    </span>
                  ))}
                </div>
              ) : null}
            </article>
          ))}
        </div>
      </Card>
    </AppShell>
  );
}
