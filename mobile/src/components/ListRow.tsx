import type { ReactNode } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { colors, spacing } from '../theme';
import { AppText } from './AppText';
import { Icon, type IconName } from './Icon';

type Props = {
  title: string;
  meta?: string;
  /** Short value shown at the right, such as a severity or a count. */
  right?: ReactNode;
  icon?: IconName;
  onPress?: () => void;
  /** Set for record codes such as INS-2026-0042. */
  mono?: boolean;
};

/** One line of a ruled list. Rows are separated by a thin rule, not by cards. */
export function ListRow({ title, meta, right, icon, onPress, mono = false }: Props) {
  const body = (
    <View style={styles.row}>
      {icon && <Icon name={icon} size={22} color="secondary" />}
      <View style={styles.text}>
        <AppText variant={mono ? 'code' : 'body'} numberOfLines={1}>
          {title}
        </AppText>
        {meta ? (
          <AppText variant="meta" color="textSecondary" numberOfLines={2}>
            {meta}
          </AppText>
        ) : null}
      </View>
      {right}
      {onPress && <Icon name="chevron-right" size={22} color="textSecondary" />}
    </View>
  );

  if (!onPress) return body;
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={meta ? `${title}. ${meta}` : title}
      style={({ pressed }) => pressed && styles.pressed}
    >
      {body}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    minHeight: 56,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  text: { flex: 1, gap: 2 },
  pressed: { backgroundColor: colors.border },
});
