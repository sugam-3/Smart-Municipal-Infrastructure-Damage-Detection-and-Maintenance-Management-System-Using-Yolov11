import type { BottomTabNavigationOptions } from '@react-navigation/bottom-tabs';
import { StyleSheet } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Icon, type IconName } from '../components';
import { colors, fonts } from '../theme';

/**
 * Shared look of every tab bar: flat, a thin rule on top, no shadow.
 * The height leaves room for the phone's bottom edge (gesture bar).
 */
export function useTabBarOptions(): BottomTabNavigationOptions {
  const insets = useSafeAreaInsets();
  return {
    headerShown: false,
    tabBarActiveTintColor: colors.primary,
    tabBarInactiveTintColor: colors.textSecondary,
    tabBarStyle: {
      backgroundColor: colors.surface,
      borderTopWidth: StyleSheet.hairlineWidth,
      borderTopColor: colors.border,
      elevation: 0,
      shadowOpacity: 0,
      height: 68 + insets.bottom,
      paddingTop: 6,
      paddingBottom: 8 + insets.bottom,
    },
    tabBarLabelStyle: { fontFamily: fonts.medium, fontSize: 12, lineHeight: 16 },
  };
}

/** The icon for one tab, in the active or inactive colour. */
export function tabIcon(name: IconName) {
  return ({ focused }: { focused: boolean }) => (
    <Icon name={name} size={24} color={focused ? 'primary' : 'textSecondary'} />
  );
}
