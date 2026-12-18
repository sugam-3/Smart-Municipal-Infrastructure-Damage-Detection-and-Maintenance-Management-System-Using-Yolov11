import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { OfficerCompletedScreen } from '../screens/tasks/OfficerCompletedScreen';
import { OfficerTasksScreen } from '../screens/tasks/OfficerTasksScreen';
import { placeholder } from '../screens/PlaceholderScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { OfficerTabParamList } from './types';

const Tab = createBottomTabNavigator<OfficerTabParamList>();

const Profile = placeholder('Profile', 'Your account details and sign out.');

export function OfficerTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Tasks" component={OfficerTasksScreen} options={{ tabBarIcon: tabIcon('wrench-outline') }} />
      <Tab.Screen name="Completed" component={OfficerCompletedScreen} options={{ tabBarIcon: tabIcon('check-all') }} />
      <Tab.Screen name="Profile" component={Profile} options={{ tabBarIcon: tabIcon('account-outline') }} />
    </Tab.Navigator>
  );
}
