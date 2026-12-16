import { StyleSheet, View } from 'react-native';

import { colors } from '../theme';

export function Divider() {
  return <View style={{ height: StyleSheet.hairlineWidth, backgroundColor: colors.border }} />;
}
