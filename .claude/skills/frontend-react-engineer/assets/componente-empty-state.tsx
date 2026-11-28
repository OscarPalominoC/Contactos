import React from 'react';

export interface EmptyStateProps {
  /** Título principal descriptivo del estado */
  title: string;
  /** Explicación contextual de por qué está vacío o cómo poblarlo */
  description?: string;
  /** Ícono visual (Lucide Icon o SVG) */
  icon?: React.ReactNode;
  /** Botón o acción de llamada a la acción (ej: "+ Crear registro" o "Limpiar filtros") */
  action?: React.ReactNode;
  /** Clases CSS adicionales para personalización */
  className?: string;
}

/**
 * Componente EmptyState (Transposición directa del patrón {% empty %} de Jinja2)
 * Se renderiza de forma obligatoria cuando una lista, tabla o búsqueda no arroja registros.
 */
export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  icon,
  action,
  className = '',
}) => {
  return (
    <div
      role="status"
      aria-live="polite"
      className={`flex flex-col items-center justify-center py-12 px-4 text-center border-2 border-dashed border-neutral-200 rounded-xl bg-neutral-50/50 ${className}`}
    >
      {icon ? (
        <div className="w-12 h-12 flex items-center justify-center text-neutral-400 mb-3" aria-hidden="true">
          {icon}
        </div>
      ) : (
        <div className="w-12 h-12 flex items-center justify-center text-neutral-400 mb-3" aria-hidden="true">
          <svg
            className="w-8 h-8"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth="1.5"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M20.25 7.5l-.625 10.632a2.25 2.25 0 01-2.247 2.118H6.622a2.25 2.25 0 01-2.247-2.118L3.75 7.5m8.25 3v6.75m0 0l-3-3m3 3l3-3M3.375 7.5h17.25c.621 0 1.125-.504 1.125-1.125v-1.5c0-.621-.504-1.125-1.125-1.125H3.375c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125z"
            />
          </svg>
        </div>
      )}

      <h3 className="text-base font-semibold text-neutral-800">{title}</h3>

      {description && (
        <p className="text-sm text-neutral-500 mt-1 max-w-sm leading-relaxed">{description}</p>
      )}

      {action && <div className="mt-5">{action}</div>}
    </div>
  );
};

