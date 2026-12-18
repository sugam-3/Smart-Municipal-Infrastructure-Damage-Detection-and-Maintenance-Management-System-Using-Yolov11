import { useNavigation } from '@react-navigation/native';

import { ProfileView } from './ProfileView';

/** Profile as a screen pushed on top of the tabs (engineer and administrator). */
export function ProfileScreen() {
  const navigation = useNavigation();
  return <ProfileView onBack={() => navigation.goBack()} />;
}

/** Profile as a tab of its own (officer). */
export function ProfileTab() {
  return <ProfileView />;
}
