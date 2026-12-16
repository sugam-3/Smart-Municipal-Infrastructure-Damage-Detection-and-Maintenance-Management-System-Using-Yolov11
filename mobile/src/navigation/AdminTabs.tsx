import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { placeholder } from '../screens/PlaceholderScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { AdminTabParamList } from './types';

const Tab = createBottomTabNavigator<AdminTabParamList>();

const Overview = placeholder('Overview', 'System figures and recent activity.');
const Users = placeholder('Users', 'Approve sign-ups, assign roles and disable accounts.');
const Records = placeholder('Records', 'Inspections and maintenance tasks across the system.');
const Analytics = placeholder('Analytics', 'Damage by category, severity and ward, and task status.');

export function AdminTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Overview" component={Overview} options={{ tabBarIcon: tabIcon('view-dashboard-outline') }} />
      <Tab.Screen name="Users" component={Users} options={{ tabBarIcon: tabIcon('account-group-outline') }} />
      <Tab.Screen name="Records" component={Records} options={{ tabBarIcon: tabIcon('file-document-multiple-outline') }} />
      <Tab.Screen name="Analytics" component={Analytics} options={{ tabBarIcon: tabIcon('chart-box-outline') }} />
    </Tab.Navigator>
  );
}
