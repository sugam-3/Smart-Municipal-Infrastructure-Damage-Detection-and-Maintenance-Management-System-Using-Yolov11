import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { AdminOverviewScreen } from '../screens/admin/AdminOverviewScreen';
import { AnalyticsScreen } from '../screens/admin/AnalyticsScreen';
import { RecordsScreen } from '../screens/admin/RecordsScreen';
import { UsersScreen } from '../screens/admin/UsersScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { AdminTabParamList } from './types';

const Tab = createBottomTabNavigator<AdminTabParamList>();

export function AdminTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Overview" component={AdminOverviewScreen} options={{ tabBarIcon: tabIcon('view-dashboard-outline') }} />
      <Tab.Screen name="Users" component={UsersScreen} options={{ tabBarIcon: tabIcon('account-group-outline') }} />
      <Tab.Screen name="Records" component={RecordsScreen} options={{ tabBarIcon: tabIcon('file-document-multiple-outline') }} />
      <Tab.Screen name="Analytics" component={AnalyticsScreen} options={{ tabBarIcon: tabIcon('chart-box-outline') }} />
    </Tab.Navigator>
  );
}
