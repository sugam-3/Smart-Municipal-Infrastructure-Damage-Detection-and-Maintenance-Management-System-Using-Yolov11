import { StyleSheet, View } from 'react-native';

import { spacing } from '../theme';
import { AppText } from './AppText';
import { Icon } from './Icon';

type Props = { tone: 'error' | 'info'; message: string };

/** A message above or below a form: a failed sign-in, an ended session. */
export function FormMessage({ tone, message }: Props) {
  return (
    <View style={styles.row} accessibilityRole="alert" accessible>
      <Icon name={tone === 'error' ? 'alert-circle-outline' : 'information-outline'} size={20} color={tone === 'error' ? 'error' : 'secondary'} />
      <View style={styles.text}>
        <AppText color={tone === 'error' ? 'error' : 'textPrimary'}>{message}</AppText>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: spacing.sm, alignItems: 'flex-start' },
  text: { flex: 1 },
});
