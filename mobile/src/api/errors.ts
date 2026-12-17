import { isAxiosError } from 'axios';

export type ApiFailure = {
  /** HTTP status, or null when the server could not be reached. */
  status: number | null;
  code: string;
  message: string;
  /** Messages for individual form fields, keyed by field name. */
  fields: Record<string, string[]>;
};

/** Turns any failed request into one shape the screens can rely on. */
export function parseApiError(error: unknown): ApiFailure {
  if (isAxiosError(error)) {
    if (error.response) {
      const body = error.response.data?.error;
      return {
        status: error.response.status,
        code: body?.code ?? 'server_error',
        message: body?.message ?? `The server returned an error (${error.response.status}).`,
        fields: body?.fields ?? {},
      };
    }
    return {
      status: null,
      code: 'network',
      message: 'Cannot reach the server. Check your connection and the server address.',
      fields: {},
    };
  }
  return { status: null, code: 'unknown', message: 'Something went wrong.', fields: {} };
}
