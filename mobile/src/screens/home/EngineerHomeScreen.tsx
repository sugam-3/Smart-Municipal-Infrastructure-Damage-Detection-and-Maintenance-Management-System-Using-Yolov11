import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useState } from 'react';
import { ActivityIndicator, RefreshControl, StyleSheet, View } from 'react-native';

import { getEngineerDashboard } from '../../api/dashboard';
import { parseApiError } from '../../api/errors';
import type { EngineerDashboard } from '../../api/types';
import { useAuth } from '../../auth/AuthContext';
import {
  AppText,
  Button,
  FormMessage,
  InspectionRow,
  Screen,
  ScreenHeader,
  SectionHeader,
  StatBlock,
} from '../../components';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList>;

/** The engineer's start screen: what needs review, this month's figures, the latest records. */
export function EngineerHomeScreen() {
  const navigation = useNavigation<Nav>();
  const { state } = useAuth();
  const name = state.status === 'signedIn' ? state.user.full_name : '';
  const [data, setData] = useState<EngineerDashboard | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setData(await getEngineerDashboard());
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

  const open = (id: number) => navigation.navigate('InspectionDetail', { id });
  const stats = data?.stats;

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
      <ScreenHeader title="Home" subtitle={name} />
      <Button label="New inspection" icon="plus" fullWidth onPress={() => navigation.navigate('NewInspection')} />

      {!data && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
      {error && (
        <View style={styles.gap}>
          <FormMessage tone="error" message={error} />
          <Button label="Try again" variant="secondary" onPress={load} />
        </View>
      )}

      {data && stats && (
        <>
          <SectionHeader label="Needs attention" />
          <View style={styles.stats}>
            <StatBlock value={stats.awaiting_review} label="Awaiting review" />
            <StatBlock value={stats.serious_awaiting_review} label="High or critical, awaiting review" />
          </View>
          <View style={styles.stats}>
            <StatBlock value={stats.tasks_pending_assignment} label="Requests with no officer" />
            <StatBlock value={stats.tasks_overdue} label="Overdue tasks" />
          </View>

          <SectionHeader label="This month" />
          <View style={styles.stats}>
            <StatBlock value={stats.inspections_this_month} label="Inspections, all engineers" />
            <StatBlock value={stats.my_inspections_this_month} label="Inspections, yours" />
          </View>

          <SectionHeader label="Review queue" />
          {data.review_queue.length === 0 ? (
            <AppText color="textSecondary" style={styles.empty}>
              Nothing is waiting for review.
            </AppText>
          ) : (
            data.review_queue.map((item) => <InspectionRow key={item.id} item={item} onPress={() => open(item.id)} />)
          )}
          {stats.awaiting_review > data.review_queue.length && (
            <View style={styles.more}>
              <Button
                label={`See all ${stats.awaiting_review}`}
                variant="quiet"
                onPress={() => navigation.navigate('EngineerTabs', { screen: 'Inspections', params: { status: 'completed' } })}
              />
            </View>
          )}

          <SectionHeader label="Recent inspections" />
          {data.recent.length === 0 ? (
            <AppText color="textSecondary" style={styles.empty}>
              No inspections yet. Start with New inspection.
            </AppText>
          ) : (
            data.recent.map((item) => <InspectionRow key={item.id} item={item} onPress={() => open(item.id)} />)
          )}
          <View style={styles.more}>
            <Button
              label="All inspections"
              variant="quiet"
              onPress={() => navigation.navigate('EngineerTabs', { screen: 'Inspections' })}
            />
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
  empty: { paddingTop: spacing.md },
  more: { alignItems: 'flex-start', paddingTop: spacing.xs },
});
