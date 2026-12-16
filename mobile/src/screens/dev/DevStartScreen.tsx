import { isAxiosError } from 'axios';
import { useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { api } from '../../api/client';
import { getHealth } from '../../api/health';
import { AppText, Button, ListRow, Screen, ScreenHeader, SectionHeader } from '../../components';
import type { RootStackParamList } from '../../navigation/types';
import { spacing } from '../../theme';

type Check = { state: 'checking' } | { state: 'ok' } | { state: 'error'; message: string };

function describe(error: unknown): string {
  if (isAxiosError(error) && error.response) {
    return error.response.data?.error?.message ?? `Server error ${error.response.status}`;
  }
  return 'Cannot reach the server. Check the address, Wi-Fi and firewall.';
}

/** Temporary. Lets each role's screens be opened before sign-in exists. */
export function DevStartScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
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
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="Smart Municipal" subtitle="Development preview" />

      <SectionHeader label="Server" />
      <View style={styles.server}>
        <AppText variant="code" color="textSecondary">
          {String(api.defaults.baseURL)}
        </AppText>
        {check.state === 'checking' && <AppText color="textSecondary">Checking the connection…</AppText>}
        {check.state === 'ok' && <AppText color="success">Server and database connected</AppText>}
        {check.state === 'error' && <AppText color="error">{check.message}</AppText>}
        <Button
          label="Check again"
          variant="secondary"
          icon="refresh"
          onPress={runCheck}
          loading={check.state === 'checking'}
        />
      </View>

      <SectionHeader label="Open the app as" />
      <ListRow
        icon="hard-hat"
        title="Municipal Engineer"
        meta="Home, Inspections, Map, Tasks, More"
        onPress={() => navigation.navigate('EngineerTabs')}
      />
      <ListRow
        icon="wrench-outline"
        title="Maintenance Officer"
        meta="Tasks, Completed, Profile"
        onPress={() => navigation.navigate('OfficerTabs')}
      />
      <ListRow
        icon="shield-account-outline"
        title="Administrator"
        meta="Overview, Users, Records, Analytics"
        onPress={() => navigation.navigate('AdminTabs')}
      />

      <SectionHeader label="Reference" />
      <ListRow
        icon="palette-outline"
        title="Design system"
        meta="Colours, type and components"
        onPress={() => navigation.navigate('DesignReference')}
      />

      <View style={styles.note}>
        <AppText variant="meta" color="textSecondary">
          This screen is temporary. Sign-in replaces it, and your role will then come from the server.
        </AppText>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  server: { gap: spacing.md, paddingVertical: spacing.md },
  note: { marginTop: spacing.xl },
});
