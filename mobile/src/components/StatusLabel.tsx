import { StyleSheet, View } from 'react-native';

import { colors, spacing, type ColorName } from '../theme';
import { AppText } from './AppText';

type Tone = { label: string; color: ColorName };

const INSPECTION: Record<string, Tone> = {
  submitted: { label: 'Submitted', color: 'textSecondary' },
  processing: { label: 'Processing', color: 'secondary' },
  completed: { label: 'Awaiting review', color: 'primary' },
  failed: { label: 'Detection failed', color: 'error' },
  reviewed: { label: 'Reviewed', color: 'success' },
};

const TASK: Record<string, Tone> = {
  pending: { label: 'Pending', color: 'warning' },
  assigned: { label: 'Assigned', color: 'secondary' },
  in_progress: { label: 'In progress', color: 'accent' },
  completed: { label: 'Completed', color: 'success' },
  cancelled: { label: 'Cancelled', color: 'textSecondary' },
};

const ACCOUNT: Record<string, Tone> = {
  pending: { label: 'Awaiting approval', color: 'warning' },
  active: { label: 'Active', color: 'success' },
  disabled: { label: 'Disabled', color: 'textSecondary' },
};

type Props = { kind: 'inspection' | 'task' | 'account'; status: string };

/** A small square and a word. Not a pill. */
export function StatusLabel({ kind, status }: Props) {
  const tone = (kind === 'inspection' ? INSPECTION : kind === 'task' ? TASK : ACCOUNT)[status] ?? {
    label: status,
    color: 'textSecondary' as ColorName,
  };
  return (
    <View style={styles.wrap} accessible accessibilityLabel={`Status: ${tone.label}`}>
      <View style={[styles.mark, { backgroundColor: colors[tone.color] }]} />
      <AppText variant="label" color={tone.color}>
        {tone.label}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  mark: { width: 8, height: 8 },
});
