import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { placeholder } from '../screens/PlaceholderScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { OfficerTabParamList } from './types';

const Tab = createBottomTabNavigator<OfficerTabParamList>();

const Tasks = placeholder('Tasks', 'Your assigned repair work: start a task, add photos and complete it.');
const Completed = placeholder('Completed', 'Repairs you have finished.');
const Profile = placeholder('Profile', 'Your account details and sign out.');

export function OfficerTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Tasks" component={Tasks} options={{ tabBarIcon: tabIcon('wrench-outline') }} />
      <Tab.Screen name="Completed" component={Completed} options={{ tabBarIcon: tabIcon('check-all') }} />
      <Tab.Screen name="Profile" component={Profile} options={{ tabBarIcon: tabIcon('account-outline') }} />
    </Tab.Navigator>
  );
}
