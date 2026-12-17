import axios, { isAxiosError } from 'axios';

const baseURL = process.env.EXPO_PUBLIC_API_URL;

if (!baseURL) {
  throw new Error('EXPO_PUBLIC_API_URL is missing. Add it to mobile/.env.');
}

/** The one Axios instance every API call in the app goes through. */
export const api = axios.create({ baseURL, timeout: 10000 });

let token: string | null = null;
let onSessionEnded: (() => void) | null = null;

/** Set after sign-in; every later request carries it automatically. */
export function setAuthToken(value: string | null) {
  token = value;
}

export function getAuthToken(): string | null {
  return token;
}

/** Full address of a server-relative path such as /api/images/9. */
export function serverUrl(path: string): string {
  return String(baseURL).replace(/\/api\/?$/, '') + path;
}

/** Called when the server says the session is no longer valid. */
export function setSessionEndedHandler(handler: (() => void) | null) {
  onSessionEnded = handler;
}

api.interceptors.request.use((config) => {
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // A 401 on a request that carried a token means the session has ended.
    // A wrong password at sign-in has no token yet, so it is not treated this way.
    if (isAxiosError(error) && error.response?.status === 401 && token) {
      onSessionEnded?.();
    }
    return Promise.reject(error);
  },
);
