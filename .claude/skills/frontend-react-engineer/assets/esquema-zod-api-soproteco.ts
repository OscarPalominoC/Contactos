/**
 * esquema-zod-api-soproteco.ts
 * Esquemas de validación Zod en frontera para respuestas de API de SOPROTECO:
 * - Sobre paginado data / meta / links (§7.1)
 * - Errores RFC 7807 (ProblemDetail)
 * - Usuario y entidades comunes
 */

import { z } from 'zod';

/**
 * Función genérica de orden superior para tipar y validar respuestas paginadas.
 * Garantiza que la API cumpla el contrato institucional de SOPROTECO §7.1.
 */
export const paginaDe = <T extends z.ZodTypeAny>(itemSchema: T) =>
  z.object({
    data: z.array(itemSchema),
    meta: z.object({
      page_number: z.number().int().min(1),
      page_size: z.number().int().min(1).max(100),
      total: z.number().int().min(0),
      total_filtered: z.number().int().min(0).optional(),
    }),
    links: z.object({
      self: z.string(),
      next: z.string().nullable().optional(),
      prev: z.string().nullable().optional(),
      first: z.string().optional(),
      last: z.string().optional(),
    }),
  });

/**
 * Esquema de error estándar RFC 7807 (application/problem+json).
 */
export const ProblemDetailSchema = z.object({
  type: z.string().default('about:blank'),
  title: z.string(),
  status: z.number().int(),
  detail: z.string().optional(),
  instance: z.string().optional(),
  request_id: z.string().optional(),
  errors: z
    .array(
      z.object({
        field: z.string().optional(),
        message: z.string(),
      })
    )
    .optional(),
});
export type ProblemDetail = z.infer<typeof ProblemDetailSchema>;

/**
 * Esquema de entidad de usuario común.
 */
export const UsuarioSchema = z.object({
  id: z.string().uuid(),
  email: z.string().email(),
  nombre_completo: z.string().min(1),
  rol: z.enum(['ADMIN', 'OPERADOR', 'AUDITOR', 'VIEWER']),
  is_active: z.boolean(),
});
export type Usuario = z.infer<typeof UsuarioSchema>;

