import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { StyleSheet, View } from 'react-native';

import { AppText, Button, Icon, Screen } from '../../components';
import type { RootStackParamList } from '../../navigation/types';
import { spacing } from '../../theme';

export function PendingApprovalScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'PendingApproval'>>();
  const justRegistered = params.reason === 'registered';

  return (
    <Screen edges={['top', 'bottom']}>
      <View style={styles.body}>
        <Icon name="account-clock-outline" size={40} color="secondary" />
        <AppText variant="title" accessibilityRole="header">
          {justRegistered ? 'Request sent' : 'Waiting for approval'}
        </AppText>
        <AppText color="textSecondary">
          {justRegistered
            ? 'Your account request has been recorded.'
            : 'Your account has not been approved yet.'}{' '}
          An administrator must approve it and give you a role before you can sign in. Ask your
          administrator if it is taking long.
        </AppText>
        <Button
          label="Back to sign in"
          onPress={() => navigation.popTo('Login')}
          variant="secondary"
        />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  body: { flex: 1, justifyContent: 'center', gap: spacing.lg },
});
