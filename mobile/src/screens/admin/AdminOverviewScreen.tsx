import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useState } from 'react';
import { ActivityIndicator, RefreshControl, StyleSheet, View } from 'react-native';

import { getAdminDashboard } from '../../api/admin';
import { parseApiError } from '../../api/errors';
import type { AdminDashboard } from '../../api/types';
import { useAuth } from '../../auth/AuthContext';
import { AppText, Button, FormMessage, ListRow, Screen, ScreenHeader, SectionHeader, StatBlock } from '../../components';
import { describeAction } from '../../inspections/labels';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';
import { formatDateTime } from '../../utils/format';

type Nav = NativeStackNavigationProp<RootStackParamList>;

/** The administrator's start screen: what needs a decision, system figures and recent activity. */
export function AdminOverviewScreen() {
  const navigation = useNavigation<Nav>();
  const { state, signOut } = useAuth();
  const name = state.status === 'signedIn' ? state.user.full_name : '';
  const [data, setData] = useState<AdminDashboard | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setData(await getAdminDashboard());
      setError(null);
    } catch (failure) {
      setError(parseApiError(failure).message);
    } finally {
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const review = data ? (data.inspections.by_status.completed ?? 0) + (data.inspections.by_status.failed ?? 0) : 0;
  const pending = data?.users.pending_approval ?? 0;

  return (
    <Screen
      scroll
      refreshControl={
        <RefreshControl
          refreshing={refreshing}
          onRefresh={() => {
            setRefreshing(true);
            void load();
          }}
        />
      }
    >
      <ScreenHeader
        title="Overview"
        subtitle={name}
        // Temporary: the Profile screen in step 4.9 takes over signing out.
        right={<Button label="Sign out" variant="quiet" icon="logout" onPress={signOut} />}
      />
      {!data && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
      {error && (
        <View style={styles.gap}>
          <FormMessage tone="error" message={error} />
          <Button label="Try again" variant="secondary" onPress={load} />
        </View>
      )}

      {data && (
        <>
          {data.system.detection_is_simulated && (
            <View style={styles.gap}>
              <FormMessage tone="info" message="Damage detection is simulated. Results are test data until the trained model is connected." />
            </View>
          )}

          <SectionHeader label="Needs a decision" />
          {pending > 0 ? (
            <ListRow
              title={`${pending} ${pending === 1 ? 'account' : 'accounts'} waiting for approval`}
              meta="Choose a role and approve, or reject."
              icon="account-clock-outline"
              onPress={() => navigation.navigate('AdminTabs', { screen: 'Users', params: { status: 'pending' } })}
            />
          ) : (
            <AppText color="textSecondary" style={styles.gap}>
              No account is waiting for approval.
            </AppText>
          )}

          <View style={styles.stats}>
            <StatBlock value={review} label="Inspections awaiting review" />
            <StatBlock value={data.tasks.overdue} label="Overdue tasks" />
          </View>

          <SectionHeader label="System" />
          <View style={styles.stats}>
            <StatBlock value={data.inspections.total} label="Inspections" />
            <StatBlock value={Object.values(data.users.active_by_role).reduce((a, b) => a + b, 0)} label="Active users" />
          </View>
          <View style={styles.stats}>
            <StatBlock value={data.reports.inspections_with_reports} label="Inspections with a report" />
            <StatBlock value={data.users.disabled} label="Disabled accounts" />
          </View>

          <SectionHeader label="Recent activity" />
          {data.recent_activity.length === 0 ? (
            <AppText color="textSecondary" style={styles.gap}>
              Nothing has happened yet.
            </AppText>
          ) : (
            data.recent_activity.map((entry) => (
              <ListRow
                key={entry.id}
                title={describeAction(entry.action)}
                meta={`${entry.actor?.full_name ?? 'System'}, ${formatDateTime(entry.created_at)}`}
              />
            ))
          )}
          <View style={styles.more}>
            <Button label="All activity" variant="quiet" onPress={() => navigation.navigate('AuditLog')} />
          </View>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  wait: { marginTop: spacing.xl },
  gap: { gap: spacing.md, paddingTop: spacing.md },
  stats: { flexDirection: 'row', gap: spacing.lg, paddingTop: spacing.md },
  more: { alignItems: 'flex-start', paddingTop: spacing.xs },
});
