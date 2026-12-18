import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { EngineerHomeScreen } from '../screens/home/EngineerHomeScreen';
import { InspectionsListScreen } from '../screens/inspections/InspectionsListScreen';
import { MapScreen } from '../screens/map/MapScreen';
import { EngineerTasksScreen } from '../screens/tasks/EngineerTasksScreen';
import { MoreScreen } from '../screens/profile/MoreScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { EngineerTabParamList } from './types';

const Tab = createBottomTabNavigator<EngineerTabParamList>();


export function EngineerTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Home" component={EngineerHomeScreen} options={{ tabBarIcon: tabIcon('home-variant-outline') }} />
      <Tab.Screen name="Inspections" component={InspectionsListScreen} options={{ tabBarIcon: tabIcon('clipboard-text-outline') }} />
      <Tab.Screen name="Map" component={MapScreen} options={{ tabBarIcon: tabIcon('map-outline') }} />
      <Tab.Screen name="Tasks" component={EngineerTasksScreen} options={{ tabBarIcon: tabIcon('wrench-outline') }} />
      <Tab.Screen name="More" component={MoreScreen} options={{ tabBarIcon: tabIcon('dots-horizontal') }} />
    </Tab.Navigator>
  );
}
