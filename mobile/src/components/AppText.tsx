import type { ReactNode } from 'react';
import { Text, type StyleProp, type TextStyle } from 'react-native';

import { colors, textStyles, type ColorName, type TextVariant } from '../theme';

type Props = {
  variant?: TextVariant;
  color?: ColorName;
  style?: StyleProp<TextStyle>;
  children: ReactNode;
  numberOfLines?: number;
  accessibilityRole?: 'header' | 'text';
};

export function AppText({
  variant = 'body',
  color = 'textPrimary',
  style,
  children,
  numberOfLines,
  accessibilityRole,
}: Props) {
  return (
    <Text
      // Large system fonts are respected, but capped so layouts do not break.
      maxFontSizeMultiplier={1.4}
      numberOfLines={numberOfLines}
      accessibilityRole={accessibilityRole}
      style={[textStyles[variant], { color: colors[color] }, style]}
    >
      {children}
    </Text>
  );
}
