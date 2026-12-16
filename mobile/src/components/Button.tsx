import { ActivityIndicator, Pressable, StyleSheet, View } from 'react-native';

import { colors, radius, spacing, TOUCH } from '../theme';
import { AppText } from './AppText';
import { Icon, type IconName } from './Icon';

type Props = {
  label: string;
  onPress: () => void;
  /** Use one filled (primary) button per screen. */
  variant?: 'primary' | 'secondary' | 'quiet';
  icon?: IconName;
  loading?: boolean;
  disabled?: boolean;
  fullWidth?: boolean;
};

export function Button({
  label,
  onPress,
  variant = 'primary',
  icon,
  loading = false,
  disabled = false,
  fullWidth = false,
}: Props) {
  const inactive = disabled || loading;
  const filled = variant === 'primary';
  const textColor = filled ? 'onPrimary' : 'primary';

  return (
    <Pressable
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: inactive, busy: loading }}
      style={({ pressed }) => [
        styles.base,
        fullWidth && styles.full,
        filled && styles.filled,
        variant === 'secondary' && styles.outlined,
        pressed && !inactive && (filled ? styles.filledPressed : styles.quietPressed),
        inactive && styles.inactive,
      ]}
    >
      <View style={styles.content}>
        {loading ? (
          <ActivityIndicator size="small" color={filled ? colors.onPrimary : colors.primary} />
        ) : (
          icon && <Icon name={icon} size={20} color={textColor} />
        )}
        <AppText variant="label" color={textColor} style={styles.label}>
          {label}
        </AppText>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    minHeight: TOUCH,
    paddingHorizontal: spacing.lg,
    borderRadius: radius.sm,
    justifyContent: 'center',
    alignSelf: 'flex-start',
  },
  full: { alignSelf: 'stretch' },
  filled: { backgroundColor: colors.primary },
  filledPressed: { backgroundColor: colors.secondary },
  outlined: { borderWidth: 1, borderColor: colors.primary },
  quietPressed: { backgroundColor: colors.border },
  inactive: { opacity: 0.45 },
  content: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: spacing.sm },
  label: { fontSize: 15, lineHeight: 20 },
});
