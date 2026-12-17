import { Pressable, StyleSheet, View } from 'react-native';

import type { InspectionSummary } from '../api/types';
import { CATEGORY_LABEL } from '../inspections/labels';
import { colors, spacing } from '../theme';
import { formatDate } from '../utils/format';
import { AppText } from './AppText';
import { Icon } from './Icon';
import { SeverityIndicator } from './SeverityIndicator';
import { StatusLabel } from './StatusLabel';

type Props = { item: InspectionSummary; onPress: () => void };

/** One inspection in a ruled list: code and severity on top, then status, place and date. */
export function InspectionRow({ item, onPress }: Props) {
  const place = item.address ?? (item.ward_no !== null ? `Ward ${item.ward_no}` : 'No address');
  const severity = item.overall_severity ?? 'none';
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={`${item.reference_code}, ${CATEGORY_LABEL[item.category]}, severity ${severity}, ${place}`}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.body}>
        <View style={styles.top}>
          <AppText variant="code">{item.reference_code}</AppText>
          {item.detection_status === 'damage_found' ? (
            <SeverityIndicator severity={item.overall_severity} />
          ) : item.detection_status === 'no_damage' ? (
            <AppText variant="label" color="textSecondary">
              No damage
            </AppText>
          ) : null}
        </View>
        <View style={styles.bottom}>
          <StatusLabel kind="inspection" status={item.status} />
          <AppText variant="meta" color="textSecondary" numberOfLines={1} style={styles.place}>
            {CATEGORY_LABEL[item.category]} · {place} · {formatDate(item.created_at)}
          </AppText>
        </View>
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
  body: { flex: 1, gap: spacing.sm },
  top: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  bottom: { gap: spacing.xs },
  place: { flexShrink: 1 },
});
