import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useState } from 'react';
import { ActivityIndicator, RefreshControl, StyleSheet, View } from 'react-native';

import { getAdminDashboard } from '../../api/admin';
import { parseApiError } from '../../api/errors';
import type { AdminDashboard } from '../../api/types';
import { AppText, BarRow, Button, FormMessage, Screen, ScreenHeader, SectionHeader } from '../../components';
import { CATEGORY_LABEL } from '../../inspections/labels';
import { colors, severityColors, SEVERITIES, spacing } from '../../theme';

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const monthName = (key: string) => `${MONTHS[Number(key.slice(5)) - 1]} ${key.slice(0, 4)}`;

const INSPECTION_STATUS: Record<string, string> = {
  submitted: 'Submitted',
  processing: 'Processing',
  completed: 'Awaiting review',
  failed: 'Detection failed',
  reviewed: 'Reviewed',
};
const TASK_STATUS: Record<string, string> = {
  pending: 'Pending',
  assigned: 'Assigned',
  in_progress: 'In progress',
  completed: 'Completed',
  cancelled: 'Cancelled',
};

/** Counts taken from the database each time: damage by severity, category and ward, task progress, monthly trend. */
export function AnalyticsScreen() {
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

  const insp = data?.inspections;
  const maxOf = (values: number[]) => Math.max(1, ...values);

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
      <ScreenHeader title="Analytics" subtitle={insp ? `${insp.total} inspections` : undefined} />
      {!data && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
      {error && (
        <View style={styles.gap}>
          <FormMessage tone="error" message={error} />
          <Button label="Try again" variant="secondary" onPress={load} />
        </View>
      )}

      {data && insp && (
        <>
          <SectionHeader label="By severity" />
          {[...SEVERITIES].reverse().map((level) => (
            <BarRow
              key={level}
              label={level}
              value={insp.by_severity[level] ?? 0}
              max={maxOf(Object.values(insp.by_severity))}
              color={severityColors[level]}
            />
          ))}
          <BarRow label="No damage found" value={insp.by_severity.None ?? 0} max={maxOf(Object.values(insp.by_severity))} color={colors.secondary} />

          <SectionHeader label="By category" />
          {Object.entries(insp.by_category).map(([key, value]) => (
            <BarRow key={key} label={CATEGORY_LABEL[key as keyof typeof CATEGORY_LABEL] ?? key} value={value} max={maxOf(Object.values(insp.by_category))} />
          ))}

          <SectionHeader label="Inspection status" />
          {Object.entries(insp.by_status).map(([key, value]) => (
            <BarRow key={key} label={INSPECTION_STATUS[key] ?? key} value={value} max={maxOf(Object.values(insp.by_status))} color={colors.secondary} />
          ))}

          <SectionHeader label="Busiest wards" />
          {data.wards.length === 0 ? (
            <AppText color="textSecondary" style={styles.gap}>
              No inspection has a ward number yet.
            </AppText>
          ) : (
            data.wards.map((ward) => (
              <BarRow
                key={ward.ward_no}
                label={`Ward ${ward.ward_no}`}
                value={ward.inspections}
                max={maxOf(data.wards.map((w) => w.inspections))}
                note={ward.serious > 0 ? `${ward.serious} high or critical` : undefined}
                color={colors.accent}
              />
            ))
          )}
          {insp.no_ward > 0 && (
            <AppText variant="meta" color="textSecondary" style={styles.gap}>
              {insp.no_ward} {insp.no_ward === 1 ? 'inspection has' : 'inspections have'} no ward number.
            </AppText>
          )}

          <SectionHeader label="Maintenance tasks" />
          {Object.entries(data.tasks.by_status).map(([key, value]) => (
            <BarRow key={key} label={TASK_STATUS[key] ?? key} value={value} max={maxOf(Object.values(data.tasks.by_status))} color={colors.accent} />
          ))}
          <AppText variant="meta" color="textSecondary" style={styles.gap}>
            {data.tasks.overdue} overdue
          </AppText>

          <SectionHeader label="Last six months" />
          {data.trend.map((month) => (
            <BarRow
              key={month.month}
              label={monthName(month.month)}
              value={month.inspections}
              max={maxOf(data.trend.map((m) => m.inspections))}
              note={`${month.tasks_completed} repairs completed`}
            />
          ))}
          <AppText variant="meta" color="textSecondary" style={styles.gap}>
            Months are counted in UTC. Bars show inspections made that month.
          </AppText>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  wait: { marginTop: spacing.xl },
  gap: { gap: spacing.md, paddingTop: spacing.md },
});
