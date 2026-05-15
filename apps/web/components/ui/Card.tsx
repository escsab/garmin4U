import { ReactNode, useId } from 'react';

export function Card({
  title,
  helpText,
  children,
}: {
  title?: string;
  helpText?: string;
  children: ReactNode;
}) {
  const tooltipId = useId();

  return (
    <section className="card">
      {title ? (
        <div className="card-head">
          <h3 className="card-title">{title}</h3>
          {helpText ? (
            <details className="card-help">
              <summary aria-label="Mostrar ayuda" aria-describedby={tooltipId}>
                ?
              </summary>
              <div id={tooltipId} className="card-help-popover" role="tooltip">
                {helpText}
              </div>
            </details>
          ) : null}
        </div>
      ) : null}
      {children}
    </section>
  );
}
