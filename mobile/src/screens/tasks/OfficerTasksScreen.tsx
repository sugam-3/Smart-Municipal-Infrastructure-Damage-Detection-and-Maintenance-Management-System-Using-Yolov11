import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { getMaintenanceDashboard } from '../../api/tasks';
import type { MaintenanceDashboard } from '../../api/types';
import { useAuth } from '../../auth/AuthContext';
import { StatBlock } from '../../components';
import { spacing } from '../../theme';
import { TaskList, type TaskOption } from './TaskList';

const OPTIONS: TaskOption[] = [
  { value: 'assigned', label: 'To start', status: 'assigned' },
  { value: 'in_progress', label: 'In progress', status: 'in_progress' },
];

const EMPTY: Record<string, string> = {
  assigned: 'Nothing is waiting for you. New work appears here when an engineer assigns it.',
  in_progress: 'You have not started any task. Open one under "To start".',
};

/** The officer's own work: a few figures, then assigned and in-progress tasks. */
export function OfficerTasksScreen() {
  const { state } = useAuth();
  const name = state.status === 'signedIn' ? state.user.full_name : undefined;
  const [stats, setStats] = useState<MaintenanceDashboard['stats'] | null>(null);

  useFocusEffect(
    useCallback(() => {
      getMaintenanceDashboard().then((d) => setStats(d.stats), () => setStats(null));
    }, []),
  );

  const header = stats ? (
    <View style={styles.stats}>
      <StatBlock value={stats.assigned} label="To start" />
      <StatBlock value={stats.in_progress} label="In progress" />
      <StatBlock value={stats.overdue} label="Overdue" />
    </View>
  ) : null;

  return <TaskList title="My tasks" subtitle={name} options={OPTIONS} showOfficer={false} header={header} emptyMessage={(o) => EMPTY[o.value]} />;
}

const styles = StyleSheet.create({ stats: { flexDirection: 'row', gap: spacing.lg, paddingVertical: spacing.md } });
