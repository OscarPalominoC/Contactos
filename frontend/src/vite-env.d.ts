/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Minutos de inactividad antes de cerrar la sesión; 0 o ausente la desactiva. */
  readonly VITE_INACTIVIDAD_MINUTOS?: string;
}

interface Window {
  /** Configuración de la sede; la escribe el contenedor en config.js a partir de EMPRESA. */
  __CHECK_CONFIG__?: { empresa?: string };
}
