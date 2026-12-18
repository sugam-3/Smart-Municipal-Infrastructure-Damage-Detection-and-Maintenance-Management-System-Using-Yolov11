import { useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';

import { useAuth } from '../../auth/AuthContext';
import { ListRow, Screen, ScreenHeader } from '../../components';
import { ROLE_LABEL } from '../../inspections/labels';
import type { RootStackParamList } from '../../navigation/types';

type Nav = NativeStackNavigationProp<RootStackParamList>;

/** The engineer's last tab: reports and the account. */
export function MoreScreen() {
  const navigation = useNavigation<Nav>();
  const { state } = useAuth();
  const user = state.status === 'signedIn' ? state.user : null;
  return (
    <Screen>
      <ScreenHeader title="More" subtitle={user ? `${user.full_name}${user.role ? ` · ${ROLE_LABEL[user.role]}` : ''}` : undefined} />
      <ListRow
        title="Reports"
        meta="Saved inspection reports and their PDFs"
        icon="file-document-outline"
        onPress={() => navigation.navigate('Reports')}
      />
      <ListRow
        title="Profile"
        meta="Your details, password and sign out"
        icon="account-outline"
        onPress={() => navigation.navigate('Profile')}
      />
    </Screen>
  );
}
