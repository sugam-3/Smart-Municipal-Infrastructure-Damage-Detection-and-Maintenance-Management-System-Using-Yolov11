import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { OfficerCompletedScreen } from '../screens/tasks/OfficerCompletedScreen';
import { OfficerTasksScreen } from '../screens/tasks/OfficerTasksScreen';
import { ProfileTab } from '../screens/profile/ProfileScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { OfficerTabParamList } from './types';

const Tab = createBottomTabNavigator<OfficerTabParamList>();


export function OfficerTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Tasks" component={OfficerTasksScreen} options={{ tabBarIcon: tabIcon('wrench-outline') }} />
      <Tab.Screen name="Completed" component={OfficerCompletedScreen} options={{ tabBarIcon: tabIcon('check-all') }} />
      <Tab.Screen name="Profile" component={ProfileTab} options={{ tabBarIcon: tabIcon('account-outline') }} />
    </Tab.Navigator>
  );
}
