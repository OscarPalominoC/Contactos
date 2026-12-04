import { MessageCircle } from "lucide-react";

import { enlaceWhatsApp, formatearTelefono } from "../../utils/formatters";

/** Enlace para escribir por WhatsApp a un celular; no muestra nada si el número no es un celular válido. */
export function EnlaceWhatsApp({ celular }: { celular: string | null | undefined }) {
  const href = enlaceWhatsApp(celular);
  if (!href) return null;
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={`Escribir por WhatsApp al ${formatearTelefono(celular)}`}
      className="enlace inline-flex min-h-6 min-w-6 items-center justify-center align-middle"
    >
      <MessageCircle aria-hidden="true" size={18} />
    </a>
  );
}
