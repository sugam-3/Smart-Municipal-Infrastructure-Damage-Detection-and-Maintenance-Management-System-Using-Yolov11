import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ScreenHeader, TabStrip } from '../../components';
import { InspectionsList } from '../inspections/InspectionsListScreen';
import { ReportsList } from '../reports/ReportsList';
import { TaskList, type TaskOption } from '../tasks/TaskList';
import { colors, spacing } from '../../theme';

type Kind = 'inspections' | 'tasks' | 'reports';

const TASK_OPTIONS: TaskOption[] = [
  { value: 'all', label: 'All' },
  { value: 'pending', label: 'Pending', status: 'pending' },
  { value: 'assigned', label: 'Assigned', status: 'assigned' },
  { value: 'in_progress', label: 'In progress', status: 'in_progress' },
  { value: 'completed', label: 'Completed', status: 'completed' },
  { value: 'cancelled', label: 'Cancelled', status: 'cancelled' },
];

/** All inspections and all maintenance tasks, one list at a time. */
export function RecordsScreen() {
  const [kind, setKind] = useState<Kind>('inspections');
  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <View style={styles.top}>
        <ScreenHeader title="Records" />
        <View style={styles.strip}>
          <TabStrip
            label="Record type"
            options={[
              { value: 'inspections', label: 'Inspections' },
              { value: 'tasks', label: 'Maintenance tasks' },
              { value: 'reports', label: 'Reports' },
            ]}
            value={kind}
            onChange={setKind}
          />
        </View>
      </View>
      <View style={styles.list}>
        {kind === 'inspections' ? (
          <InspectionsList embedded />
        ) : kind === 'reports' ? (
          <ReportsList />
        ) : (
          <TaskList title="Tasks" embedded options={TASK_OPTIONS} showOfficer emptyMessage={() => 'No maintenance task matches this filter.'} />
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.background },
  top: { paddingHorizontal: spacing.lg },
  strip: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  list: { flex: 1 },
});
