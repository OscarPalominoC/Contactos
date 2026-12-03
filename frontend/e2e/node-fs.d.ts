// El proyecto no instala @types/node: solo se declara lo que usan las pruebas E2E.
declare module "node:fs" {
  export function readFileSync(ruta: string): Uint8Array;
}

declare module "node:os" {
  export function networkInterfaces(): Record<string, { address: string; family: string | number; internal: boolean }[] | undefined>;
}
