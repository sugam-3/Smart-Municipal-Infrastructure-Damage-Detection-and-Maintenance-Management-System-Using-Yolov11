import { Pressable, StyleSheet, View } from 'react-native';

import type { ReportSummary } from '../api/types';
import { CATEGORY_LABEL } from '../inspections/labels';
import { colors, spacing } from '../theme';
import { formatDateTime } from '../utils/format';
import { AppText } from './AppText';
import { Icon } from './Icon';
import { SeverityIndicator } from './SeverityIndicator';

type Props = { report: ReportSummary; onPress: () => void };

/** One report version in a ruled list. */
export function ReportRow({ report, onPress }: Props) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={`${report.reference_code}, version ${report.version}, inspection ${report.inspection_code}`}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.body}>
        <View style={styles.top}>
          <AppText variant="code">{report.reference_code}</AppText>
          <AppText variant="label" color="textSecondary">
            Version {report.version}
          </AppText>
        </View>
        <View style={styles.top}>
          <AppText variant="meta" color="textSecondary">
            {report.inspection_code} · {CATEGORY_LABEL[report.category]}
          </AppText>
          {report.overall_severity ? <SeverityIndicator severity={report.overall_severity} /> : null}
        </View>
        <AppText variant="meta" color="textSecondary">
          {formatDateTime(report.created_at)}
          {report.is_simulated ? ' · Simulated detection' : ''}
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
