import { StyleSheet, View } from 'react-native';

import { spacing } from '../theme';
import { AppText } from './AppText';

type Props = { value: number | string; label: string };

export function StatBlock({ value, label }: Props) {
  return (
    <View style={styles.wrap} accessible accessibilityLabel={`${label}: ${value}`}>
      <AppText variant="stat">{value}</AppText>
      <AppText variant="meta" color="textSecondary">
        {label}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({ wrap: { flex: 1, gap: spacing.xs } });
