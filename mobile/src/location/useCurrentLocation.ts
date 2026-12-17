import * as Location from 'expo-location';
import { useCallback, useEffect, useState } from 'react';

export type Fix = { latitude: number; longitude: number; accuracy: number | null };

export type LocationState =
  | { status: 'locating'; fix?: Fix }
  | { status: 'ready'; fix: Fix }
  | { status: 'denied'; canAskAgain: boolean }
  | { status: 'error'; message: string };

const TIMEOUT_MS = 20000;

function withTimeout<T>(promise: Promise<T>): Promise<T> {
  return Promise.race([
    promise,
    new Promise<T>((_, reject) => setTimeout(() => reject(new Error('timeout')), TIMEOUT_MS)),
  ]);
}

/** Asks for permission, then reads the phone's position. Starts on its own. */
export function useCurrentLocation() {
  const [state, setState] = useState<LocationState>({ status: 'locating' });

  const refresh = useCallback(async () => {
    setState((previous) => ({
      status: 'locating',
      fix: previous.status === 'ready' ? previous.fix : undefined,
    }));
    try {
      const permission = await Location.requestForegroundPermissionsAsync();
      if (permission.status !== 'granted') {
        setState({ status: 'denied', canAskAgain: permission.canAskAgain });
        return;
      }
      const position = await withTimeout(
        Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High }),
      );
      setState({
        status: 'ready',
        fix: {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
        },
      });
    } catch {
      setState({
        status: 'error',
        message: 'Could not get your location. Check that location is turned on, then try again.',
      });
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { state, refresh };
}

/** One reading of the phone's position, for a "my location" button. Null when refused or unavailable. */
export async function readCurrentFix(): Promise<Fix | null> {
  try {
    const permission = await Location.requestForegroundPermissionsAsync();
    if (permission.status !== 'granted') return null;
    const position = await withTimeout(Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced }));
    return {
      latitude: position.coords.latitude,
      longitude: position.coords.longitude,
      accuracy: position.coords.accuracy,
    };
  } catch {
    return null;
  }
}
