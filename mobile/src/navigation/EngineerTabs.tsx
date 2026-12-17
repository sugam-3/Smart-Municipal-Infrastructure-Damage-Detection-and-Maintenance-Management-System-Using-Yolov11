import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { EngineerHomeScreen } from '../screens/home/EngineerHomeScreen';
import { InspectionsListScreen } from '../screens/inspections/InspectionsListScreen';
import { MapScreen } from '../screens/map/MapScreen';
import { placeholder } from '../screens/PlaceholderScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { EngineerTabParamList } from './types';

const Tab = createBottomTabNavigator<EngineerTabParamList>();

const Tasks = placeholder('Tasks', 'Maintenance requests: create them, assign officers and follow progress.');
const More = placeholder('More', 'Reports, your profile and settings.');

export function EngineerTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Home" component={EngineerHomeScreen} options={{ tabBarIcon: tabIcon('home-variant-outline') }} />
      <Tab.Screen name="Inspections" component={InspectionsListScreen} options={{ tabBarIcon: tabIcon('clipboard-text-outline') }} />
      <Tab.Screen name="Map" component={MapScreen} options={{ tabBarIcon: tabIcon('map-outline') }} />
      <Tab.Screen name="Tasks" component={Tasks} options={{ tabBarIcon: tabIcon('wrench-outline') }} />
      <Tab.Screen name="More" component={More} options={{ tabBarIcon: tabIcon('dots-horizontal') }} />
    </Tab.Navigator>
  );
}
