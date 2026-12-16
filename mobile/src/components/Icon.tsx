import { MaterialCommunityIcons } from '@expo/vector-icons';
import type { ComponentProps } from 'react';

import { colors, type ColorName } from '../theme';

export type IconName = ComponentProps<typeof MaterialCommunityIcons>['name'];

type Props = { name: IconName; size?: number; color?: ColorName };

export function Icon({ name, size = 22, color = 'textPrimary' }: Props) {
  return <MaterialCommunityIcons name={name} size={size} color={colors[color]} />;
}
