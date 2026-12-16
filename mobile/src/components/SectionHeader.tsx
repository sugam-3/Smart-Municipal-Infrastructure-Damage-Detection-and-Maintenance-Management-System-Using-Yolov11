import { StyleSheet, View } from 'react-native';

import { colors, spacing } from '../theme';
import { AppText } from './AppText';

export function SectionHeader({ label }: { label: string }) {
  return (
    <View style={styles.wrap}>
      <AppText variant="label" color="textSecondary" accessibilityRole="header">
        {label.toUpperCase()}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    marginTop: spacing.xl,
    paddingBottom: spacing.sm,
    borderBottomWidth: 1,
    borderBottomColor: colors.primary,
  },
});
