import { Pressable, StyleSheet, View } from 'react-native';

import type { TaskSummary } from '../api/types';
import { CATEGORY_LABEL, PRIORITY_LABEL } from '../inspections/labels';
import { colors, spacing } from '../theme';
import { formatDay, isOverdue } from '../utils/format';
import { AppText } from './AppText';
import { Icon } from './Icon';
import { StatusLabel } from './StatusLabel';

type Props = { task: TaskSummary; showOfficer?: boolean; onPress: () => void };

/** One maintenance task in a ruled list. */
export function TaskRow({ task, showOfficer = false, onPress }: Props) {
  const overdue = isOverdue(task);
  const place = task.inspection.address ?? (task.inspection.ward_no !== null ? `Ward ${task.inspection.ward_no}` : 'No address');
  const due = task.due_date ? `Due ${formatDay(task.due_date)}` : 'No due date';
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={`${task.reference_code}, ${PRIORITY_LABEL[task.priority]} priority, ${task.status.replace('_', ' ')}, ${place}`}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.body}>
        <View style={styles.top}>
          <AppText variant="code">{task.reference_code}</AppText>
          <AppText variant="label" color={task.priority === 'urgent' ? 'error' : 'textSecondary'}>
            {PRIORITY_LABEL[task.priority]} priority
          </AppText>
        </View>
        <StatusLabel kind="task" status={task.status} />
        <AppText variant="meta" color="textSecondary" numberOfLines={1}>
          {task.inspection.reference_code} · {CATEGORY_LABEL[task.inspection.category]} · {place}
        </AppText>
        {task.verification_outcome && task.verification_outcome !== 'verified' ? (
          <AppText variant="label" color={task.verification_outcome === 'flagged' ? 'error' : 'warning'}>
            {task.verification_outcome === 'flagged' ? 'Repair check: flagged' : 'Repair check: needs your review'}
          </AppText>
        ) : null}
        <AppText variant="meta" color={overdue ? 'error' : 'textSecondary'} numberOfLines={1}>
          {overdue ? `Overdue. ${due}` : due}
          {showOfficer ? ` · ${task.officer ? task.officer.full_name : 'No officer yet'}` : ''}
        </AppText>
      </View>
      <Icon name="chevron-right" size={22} color="textSecondary" />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  pressed: { backgroundColor: colors.border },
  body: { flex: 1, gap: spacing.xs },
  top: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
});
