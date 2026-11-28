import React, { useId, useState, type InputHTMLAttributes } from 'react';

/**
 * Plantilla de Componentes Accesibles con Estética Liquid Glass (React 18+ & TypeScript)
 * Cumple WCAG 2.1 AA / Directrices MinTIC Res. 1519 de 2020.
 */

// 1. Campo de Entrada Accesible
interface AccessibleGlassInputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  helperText?: string;
}

export function AccessibleGlassInput({
  label,
  error,
  helperText,
  ...props
}: AccessibleGlassInputProps) {
  const id = useId();
  const errorId = `${id}-error`;
  const helperId = `${id}-helper`;

  const descriptions = [
    helperText ? helperId : null,
    error ? errorId : null,
  ].filter(Boolean).join(' ') || undefined;

  return (
    <div className="flex flex-col gap-1.5 w-full">
      <label htmlFor={id} className="text-sm font-semibold">
        {label}
      </label>
      <input
        id={id}
        aria-invalid={Boolean(error)}
        aria-describedby={descriptions}
        className="glass-input transition-colors duration-200"
        {...props}
      />
      {helperText && !error && (
        <span id={helperId} className="text-xs opacity-75">
          {helperText}
        </span>
      )}
      {error && (
        <span id={errorId} role="alert" className="text-xs font-bold text-red-600 dark:text-[#ff8a8f] flex items-center gap-1">
          <span aria-hidden="true">⚠</span> {error}
        </span>
      )}
    </div>
  );
}

// 2. Tarjeta KPI con Halo Luminoso
interface GlassKpiCardProps {
  title: string;
  value: string;
  variant?: 'emerald' | 'blue' | 'amber' | 'red';
  badgeText?: string;
}

export function GlassKpiCard({ title, value, variant = 'emerald', badgeText }: GlassKpiCardProps) {
  const variantClass = `glass-kpi-${variant}`;
  const badgeVariantClass = `glass-badge-${variant}`;

  return (
    <div className={`glass-kpi ${variantClass}`}>
      <span className="text-xs uppercase font-bold tracking-wider opacity-80">{title}</span>
      <div className="text-3xl font-black mt-2">{value}</div>
      {badgeText && (
        <span className={`glass-badge ${badgeVariantClass} mt-3`}>
          <span aria-hidden="true">●</span> {badgeText}
        </span>
      )}
    </div>
  );
}

// 3. Diálogo Modal Accesible
interface GlassModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
}

export function GlassModal({ isOpen, onClose, title, children }: GlassModalProps) {
  if (!isOpen) return null;

  return (
    <div 
      className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-heading"
    >
      <div className="glass-modal max-w-lg w-full p-6">
        <div className="flex items-center justify-between mb-4 border-b border-white/10 pb-3">
          <h2 id="modal-heading" className="text-xl font-bold">{title}</h2>
          <button 
            type="button" 
            onClick={onClose}
            className="text-sm font-semibold p-1 hover:opacity-80"
            aria-label="Cerrar modal"
          >
            ✕
          </button>
        </div>
        <div className="mb-6">{children}</div>
      </div>
    </div>
  );
}

