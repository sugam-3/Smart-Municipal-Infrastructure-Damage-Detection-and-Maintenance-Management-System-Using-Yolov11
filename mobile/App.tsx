import { isAxiosError } from 'axios';
import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { api } from './src/api/client';
import { getHealth } from './src/api/health';

type Check =
  | { state: 'checking' }
  | { state: 'ok' }
  | { state: 'error'; message: string };

function describe(error: unknown): string {
  if (isAxiosError(error) && error.response) {
    return error.response.data?.error?.message ?? `Server error ${error.response.status}`;
  }
  return 'Cannot reach the server. Check the address, Wi-Fi and firewall.';
}

export default function App() {
  const [check, setCheck] = useState<Check>({ state: 'checking' });

  const runCheck = useCallback(async () => {
    setCheck({ state: 'checking' });
    try {
      await getHealth();
      setCheck({ state: 'ok' });
    } catch (error) {
      setCheck({ state: 'error', message: describe(error) });
    }
  }, []);

  useEffect(() => {
    runCheck();
  }, [runCheck]);

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Smart Municipal</Text>
      <Text style={styles.address}>{api.defaults.baseURL}</Text>

      {check.state === 'checking' && <ActivityIndicator size="large" color="#173A5E" />}
      {check.state === 'ok' && (
        <Text style={[styles.result, styles.ok]}>Server and database connected</Text>
      )}
      {check.state === 'error' && (
        <Text style={[styles.result, styles.error]}>{check.message}</Text>
      )}

      <Pressable
        style={[styles.button, check.state === 'checking' && styles.disabled]}
        onPress={runCheck}
        disabled={check.state === 'checking'}
        accessibilityRole="button"
      >
        <Text style={styles.buttonText}>Check again</Text>
      </Pressable>
      <StatusBar style="dark" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F3F4F1',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 16,
  },
  title: { fontSize: 22, fontWeight: '600', color: '#14202B' },
  address: { fontSize: 12, color: '#56636F', marginTop: 4, marginBottom: 24 },
  result: { fontSize: 15, textAlign: 'center' },
  ok: { color: '#2E6B45' },
  error: { color: '#B3261E' },
  button: {
    marginTop: 24,
    minHeight: 48,
    paddingHorizontal: 24,
    borderRadius: 8,
    backgroundColor: '#173A5E',
    justifyContent: 'center',
  },
  disabled: { opacity: 0.5 },
  buttonText: { color: '#FFFFFF', fontSize: 15, fontWeight: '600' },
});