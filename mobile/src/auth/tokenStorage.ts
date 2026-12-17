import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

const KEY = 'smart_municipal_token';

/**
 * The sign-in token is kept in the phone's secure storage (Keychain on iPhone,
 * Keystore on Android). Browsers have no such storage, so the web preview used
 * during development falls back to localStorage.
 */
export const tokenStorage = {
  async get(): Promise<string | null> {
    try {
      if (Platform.OS === 'web') return globalThis.localStorage?.getItem(KEY) ?? null;
      return await SecureStore.getItemAsync(KEY);
    } catch {
      return null;
    }
  },
  async set(value: string): Promise<void> {
    if (Platform.OS === 'web') {
      globalThis.localStorage?.setItem(KEY, value);
      return;
    }
    await SecureStore.setItemAsync(KEY, value);
  },
  async clear(): Promise<void> {
    try {
      if (Platform.OS === 'web') globalThis.localStorage?.removeItem(KEY);
      else await SecureStore.deleteItemAsync(KEY);
    } catch {
      // Nothing to remove, or storage is unavailable.
    }
  },
};
