import { useLayoutEffect, useRef, useState, type ReactNode, type RefObject } from "react";
import { createPortal } from "react-dom";

const SEPARACION = 8;
const MARGEN = 8;

interface PopoverCalendarioProps {
  /** Botón del campo junto al que se ubica el calendario. */
  ancla: RefObject<HTMLButtonElement>;
  referencia: RefObject<HTMLDivElement>;
  etiqueta: string;
  children: ReactNode;
}

/**
 * Calendario flotante que siempre queda a la vista: va en la capa superior (los paneles de vidrio recortan su
 * contenido) y se ubica con coordenadas de ventana, debajo del campo o encima; si no cabe en ninguno de los dos,
 * se corre hasta quedar dentro de la ventana, aunque tape el campo. En ventanas más bajas que el calendario,
 * `.calendario` limita su alto y permite desplazarlo.
 */
export function PopoverCalendario({ ancla, referencia, etiqueta, children }: PopoverCalendarioProps) {
  // Dentro de un <dialog> modal el popover debe ser su descendiente; si no, el resto de la página es inerte.
  const [destino] = useState<HTMLElement>(() => ancla.current?.closest("dialog") ?? document.body);
  const [posicion, setPosicion] = useState({ top: 0, left: 0 });
  const ubicar = useRef(() => {});

  ubicar.current = () => {
    const campo = ancla.current?.getBoundingClientRect();
    const caja = referencia.current;
    if (!campo || !caja) return;
    const { offsetWidth: ancho, offsetHeight: alto } = caja;
    const debajo = campo.bottom + SEPARACION;
    const encima = campo.top - SEPARACION - alto;
    const maximo = window.innerHeight - MARGEN - alto;
    const preferido = debajo > maximo && encima >= MARGEN ? encima : debajo;
    const top = Math.max(MARGEN, Math.min(preferido, maximo));
    const left = Math.max(MARGEN, Math.min(campo.left, window.innerWidth - ancho - MARGEN));
    setPosicion((previa) => (previa.top === top && previa.left === left ? previa : { top, left }));
  };

  useLayoutEffect(() => {
    referencia.current?.showPopover?.();
    const alMoverse = () => ubicar.current();
    window.addEventListener("scroll", alMoverse, true);
    window.addEventListener("resize", alMoverse);
    return () => {
      window.removeEventListener("scroll", alMoverse, true);
      window.removeEventListener("resize", alMoverse);
    };
  }, [referencia]);

  // En cada dibujo: el alto cambia según las semanas del mes.
  useLayoutEffect(() => ubicar.current());

  return createPortal(
    <div
      ref={referencia}
      role="dialog"
      aria-label={`Calendario: ${etiqueta}`}
      {...{ popover: "manual" }}
      className="glass-popover calendario z-50 p-3"
      style={{ position: "fixed", inset: "auto", margin: 0, top: posicion.top, left: posicion.left }}
    >
      {children}
    </div>,
    destino,
  );
}
