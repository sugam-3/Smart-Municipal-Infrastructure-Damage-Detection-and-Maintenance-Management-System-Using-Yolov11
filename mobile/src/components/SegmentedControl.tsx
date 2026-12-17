import { Pressable, StyleSheet, View } from 'react-native';

import { colors, radius, spacing, TOUCH } from '../theme';
import { AppText } from './AppText';
import { Icon } from './Icon';

type Props<T extends string> = {
  label: string;
  options: { value: T; label: string }[];
  value: T | null;
  onChange: (value: T) => void;
  error?: string | null;
};

/** A few exclusive choices side by side. The chosen one has a heavy outline and a tick. */
export function SegmentedControl<T extends string>({ label, options, value, onChange, error }: Props<T>) {
  return (
    <View style={styles.wrap} accessibilityRole="radiogroup" accessibilityLabel={label}>
      <AppText variant="label">{label}</AppText>
      <View style={styles.row}>
        {options.map((option) => {
          const selected = option.value === value;
          return (
            <Pressable
              key={option.value}
              onPress={() => onChange(option.value)}
              accessibilityRole="radio"
              accessibilityState={{ selected }}
              accessibilityLabel={option.label}
              style={[styles.segment, selected ? styles.selected : error ? styles.errored : styles.plain]}
            >
              {selected && <Icon name="check" size={18} color="primary" />}
              <AppText variant="label" color={selected ? 'primary' : 'textPrimary'}>
                {option.label}
              </AppText>
            </Pressable>
          );
        })}
      </View>
      {error ? (
        <AppText variant="meta" color="error">
          {error}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: spacing.xs },
  row: { flexDirection: 'row', gap: spacing.sm },
  segment: {
    flex: 1,
    minHeight: TOUCH,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.xs,
    backgroundColor: colors.surface,
    borderRadius: radius.sm,
  },
  plain: { borderWidth: 1, borderColor: colors.border },
  errored: { borderWidth: 1, borderColor: colors.error },
  selected: { borderWidth: 2, borderColor: colors.primary },
});
