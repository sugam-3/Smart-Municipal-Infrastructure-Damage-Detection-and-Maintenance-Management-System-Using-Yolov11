import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { getMe, login as loginRequest, logout as logoutRequest } from '../api/auth';
import { setAuthToken, setSessionEndedHandler } from '../api/client';
import { parseApiError } from '../api/errors';
import type { User } from '../api/types';
import { tokenStorage } from './tokenStorage';

type State =
  | { status: 'loading' }
  | { status: 'signedOut' }
  /** A saved session exists but the server could not be reached. */
  | { status: 'unreachable' }
  | { status: 'signedIn'; user: User };

type AuthValue = {
  state: State;
  /** Why the user was signed out, for example an expired session. */
  notice: string | null;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  retry: () => Promise<void>;
  /** Keep the signed-in session but with new details, and a new token after a password change. */
  updateSession: (user: User, token?: string) => Promise<void>;
};

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>({ status: 'loading' });
  const [notice, setNotice] = useState<string | null>(null);

  const endSession = useCallback(async (message: string | null = null) => {
    setAuthToken(null);
    await tokenStorage.clear();
    setNotice(message);
    setState({ status: 'signedOut' });
  }, []);

  // Any request answered with 401 while signed in ends the session.
  useEffect(() => {
    setSessionEndedHandler(() => {
      void endSession('Your session ended. Sign in again.');
    });
    return () => setSessionEndedHandler(null);
  }, [endSession]);

  /** On launch: use the saved token if there is one, and check it with the server. */
  const restore = useCallback(async () => {
    setState({ status: 'loading' });
    const saved = await tokenStorage.get();
    if (!saved) {
      setState({ status: 'signedOut' });
      return;
    }
    setAuthToken(saved);
    try {
      setState({ status: 'signedIn', user: await getMe() });
    } catch (error) {
      if (parseApiError(error).status === null) {
        setState({ status: 'unreachable' });
      } else {
        await endSession(null);
      }
    }
  }, [endSession]);

  useEffect(() => {
    void restore();
  }, [restore]);

  const signIn = useCallback(async (email: string, password: string) => {
    const result = await loginRequest(email, password); // errors go to the sign-in screen
    await tokenStorage.set(result.access_token);
    setAuthToken(result.access_token);
    setNotice(null);
    setState({ status: 'signedIn', user: result.user });
  }, []);

  const signOut = useCallback(async () => {
    try {
      await logoutRequest(); // ends the session on the server too
    } catch {
      // Signing out on this phone must work even without a connection.
    }
    await endSession(null);
  }, [endSession]);

  const updateSession = useCallback(async (user: User, token?: string) => {
    if (token) {
      await tokenStorage.set(token);
      setAuthToken(token);
    }
    setState({ status: 'signedIn', user });
  }, []);

  const value = useMemo(
    () => ({ state, notice, signIn, signOut, retry: restore, updateSession }),
    [state, notice, signIn, signOut, restore, updateSession],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider.');
  return value;
}
