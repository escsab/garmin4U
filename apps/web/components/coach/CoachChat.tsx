'use client';

import { FormEvent, useState } from 'react';

import { sendCoachMessage } from '@/lib/api';

interface ChatEntry {
  role: 'user' | 'assistant';
  content: string;
  observed?: string[];
  inferred?: string[];
  recommendations?: string[];
  uncertainty?: string[];
}

const starterPrompts = [
  '¿Cómo fue mi última semana?',
  '¿Estoy acumulando demasiada fatiga?',
  '¿Cómo progresa mi press banca?',
  'Compara este mes con el mes pasado.',
  '¿Qué debería entrenar mañana?',
];

export function CoachChat() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatEntry[]>([]);

  async function submitMessage(message: string) {
    if (!message.trim()) return;

    setMessages((prev) => [...prev, { role: 'user', content: message }]);
    setInput('');
    setLoading(true);

    try {
      const response = await sendCoachMessage({
        message,
        session_id: sessionId,
      });
      setSessionId(response.session_id);

      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: response.answer,
          observed: response.observed_facts,
          inferred: response.inferred_points,
          recommendations: response.recommendations,
          uncertainty: response.uncertainty,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content:
            'El backend del coach no está disponible ahora mismo. Confirma que el API está levantada y sincronizada.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await submitMessage(input);
  }

  return (
    <div className="chat-wrap">
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
        {starterPrompts.map((prompt) => (
          <button key={prompt} className="button" type="button" onClick={() => submitMessage(prompt)}>
            {prompt}
          </button>
        ))}
      </div>

      <div className="chat-scroll">
        {messages.length === 0 ? (
          <div className="chat-msg assistant">
            Pregunta por análisis semanal, fatiga, planificación de sesiones o equilibrio running-fuerza.
          </div>
        ) : null}

        {messages.map((message, index) => (
          <div key={`${message.role}-${index}`} className={`chat-msg ${message.role}`}>
            <strong>{message.role === 'user' ? 'Tú' : 'Coach'}</strong>
            <p style={{ margin: '6px 0 0' }}>{message.content}</p>
            {message.observed && message.observed.length > 0 ? (
              <div style={{ marginTop: 8 }}>
                <strong>Hechos observados</strong>
                <ul>
                  {message.observed.map((item, itemIndex) => (
                    <li key={`observed-${index}-${itemIndex}-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}
            {message.inferred && message.inferred.length > 0 ? (
              <div style={{ marginTop: 8 }}>
                <strong>Inferencias</strong>
                <ul>
                  {message.inferred.map((item, itemIndex) => (
                    <li key={`inferred-${index}-${itemIndex}-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}
            {message.recommendations && message.recommendations.length > 0 ? (
              <div style={{ marginTop: 8 }}>
                <strong>Acciones recomendadas</strong>
                <ul>
                  {message.recommendations.map((item, itemIndex) => (
                    <li key={`recommendation-${index}-${itemIndex}-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}
            {message.uncertainty && message.uncertainty.length > 0 ? (
              <div style={{ marginTop: 8 }}>
                <strong>Incertidumbre</strong>
                <ul>
                  {message.uncertainty.map((item, itemIndex) => (
                    <li key={`uncertainty-${index}-${itemIndex}-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        ))}
      </div>

      <form className="chat-input-row" onSubmit={onSubmit}>
        <input
          className="input"
          style={{ flex: 1 }}
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Pregunta por estado de entrenamiento, fatiga o planificación..."
        />
        <button className="button" type="submit" disabled={loading}>
          {loading ? 'Pensando...' : 'Enviar'}
        </button>
      </form>
    </div>
  );
}
