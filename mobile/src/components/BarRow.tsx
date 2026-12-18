import { StyleSheet, View } from 'react-native';

import { colors, spacing } from '../theme';
import { AppText } from './AppText';

type Props = {
  label: string;
  value: number;
  /** The value that fills the whole bar. */
  max: number;
  /** Shown after the number, such as "3 serious". */
  note?: string;
  color?: string;
};

/** A ruled row with a number and a flat bar under the label. The number is always written out. */
export function BarRow({ label, value, max, note, color = colors.primary }: Props) {
  const share = max > 0 ? Math.max(value / max, value > 0 ? 0.02 : 0) : 0;
  return (
    <View style={styles.row} accessible accessibilityLabel={`${label}: ${value}${note ? `, ${note}` : ''}`}>
      <View style={styles.top}>
        <AppText>{label}</AppText>
        <AppText variant="label">
          {value}
          {note ? <AppText variant="meta" color="textSecondary">{`  ${note}`}</AppText> : null}
        </AppText>
      </View>
      <View style={styles.track}>
        <View style={[styles.fill, { width: `${share * 100}%`, backgroundColor: color }]} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { gap: spacing.xs, paddingVertical: spacing.md, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  top: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline' },
  track: { height: 6, backgroundColor: colors.border },
  fill: { height: 6 },
});
