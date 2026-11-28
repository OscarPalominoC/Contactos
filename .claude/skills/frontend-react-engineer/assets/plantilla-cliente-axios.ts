/**
 * plantilla-cliente-axios.ts
 * Cliente Axios centralizado de SOPROTECO con interceptores para:
 * - Inyección de X-Request-ID e Idempotency-Key
 * - Token de acceso en memoria (closure seguro)
 * - Cola de refresco silencioso (Silent Refresh Queue)
 * - Transformación estandarizada de errores RFC 7807
 */

import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { z } from 'zod';

// Esquema para validar respuestas de error RFC 7807
export const ProblemSchema = z.object({
  type: z.string().optional(),
  title: z.string(),
  status: z.number().int(),
  detail: z.string().optional(),
  instance: z.string().optional(),
  request_id: z.string().optional(),
});
export type Problem = z.infer<typeof ProblemSchema>;

// Almacén seguro del token de acceso en memoria privada (closure)
let memoryAccessToken: string | null = null;

export const tokenStore = {
  get: (): string | null => memoryAccessToken,
  set: (token: string | null): void => {
    memoryAccessToken = token;
  },
  clear: (): void => {
    memoryAccessToken = null;
  },
};

const METODOS_CON_IDEMPOTENCIA = new Set(['post', 'put', 'patch']);

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

let isRefreshing = false;
let failedQueue: Array<{
  resolve: (token: string | null) => void;
  reject: (reason: unknown) => void;
}> = [];

const processQueue = (error: unknown, token: string | null = null): void => {
  failedQueue.forEach((p) => (error ? p.reject(error) : p.resolve(token)));
  failedQueue = [];
};

// ---------------------------------------------------------------------------
// Interceptor de Petición
// ---------------------------------------------------------------------------
apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  // 1. Inyectar token Bearer desde closure si existe
  const token = tokenStore.get();
  if (token) {
    config.headers.set('Authorization', `Bearer ${token}`);
  }

  // 2. Inyectar o propagar X-Request-ID
  if (!config.headers.has('X-Request-ID')) {
    config.headers.set('X-Request-ID', crypto.randomUUID());
  }

  // 3. Inyectar Idempotency-Key en operaciones mutantes
  const method = (config.method ?? '').toLowerCase();
  if (METODOS_CON_IDEMPOTENCIA.has(method) && !config.headers.has('Idempotency-Key')) {
    config.headers.set('Idempotency-Key', crypto.randomUUID());
  }

  return config;
});

// ---------------------------------------------------------------------------
// Helper de Transformación de Errores
// ---------------------------------------------------------------------------
const transformarAProblema = (error: AxiosError): Problem => {
  const parsed = ProblemSchema.safeParse(error.response?.data);
  if (parsed.success) return parsed.data;

  return {
    title: error.response?.statusText || 'Error inesperado de red',
    status: error.response?.status ?? 0,
    detail: (error.response?.data as { message?: string })?.message || error.message,
    request_id: error.response?.headers?.['x-request-id'] as string | undefined,
  };
};

// ---------------------------------------------------------------------------
// Interceptor de Respuesta
// ---------------------------------------------------------------------------
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    // Si la petición fue cancelada con AbortController, se deja fluir
    if (axios.isCancel(error)) {
      return Promise.reject(error);
    }

    const originalRequest = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined;

    // Manejo de refresco silencioso en 401 Unauthorized
    if (error.response?.status === 401 && originalRequest && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise<string | null>((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        }).then((token) => {
          if (token) originalRequest.headers.set('Authorization', `Bearer ${token}`);
          return apiClient(originalRequest);
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const refreshResponse = await axios.post(
          `${import.meta.env.VITE_API_BASE_URL || '/api/v1'}/auth/refresh`,
          {},
          { withCredentials: true }
        );

        const newToken: string | null = refreshResponse.data?.accessToken ?? null;
        tokenStore.set(newToken);

        if (newToken) {
          originalRequest.headers.set('Authorization', `Bearer ${newToken}`);
        }

        processQueue(null, newToken);
        return apiClient(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        tokenStore.clear();

        if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
          window.location.href = '/login';
        }

        return Promise.reject(transformarAProblema(refreshError as AxiosError));
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(transformarAProblema(error));
  }
);

