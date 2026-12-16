import { StyleSheet, View } from 'react-native';

import { colors, SEVERITIES, severityColors, spacing } from '../theme';
import { AppText } from './AppText';

type Props = { severity: string | null | undefined };

/**
 * Four bars plus the word. The number of filled bars and the word carry the
 * meaning, so the colour is never the only signal.
 */
export function SeverityIndicator({ severity }: Props) {
  const index = SEVERITIES.findIndex((level) => level === severity);
  const known = index >= 0;
  const tone = known ? severityColors[SEVERITIES[index]] : colors.textSecondary;
  return (
    <View
      style={styles.wrap}
      accessible
      accessibilityLabel={`Severity: ${known ? SEVERITIES[index] : 'none'}`}
    >
      <View style={styles.bars}>
        {SEVERITIES.map((level, i) => (
          <View
            key={level}
            style={[styles.bar, { backgroundColor: i <= index ? tone : colors.border }]}
          />
        ))}
      </View>
      <AppText variant="label" style={{ color: tone }}>
        {known ? SEVERITIES[index] : 'None'}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  bars: { flexDirection: 'row', gap: 2 },
  bar: { width: 12, height: 6 },
});
