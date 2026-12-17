import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';

import { PlaceholderScreen, placeholder } from '../screens/PlaceholderScreen';
import { tabIcon, useTabBarOptions } from './tabOptions';
import type { EngineerTabParamList, RootStackParamList } from './types';

const Tab = createBottomTabNavigator<EngineerTabParamList>();

function Home() {
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  return (
    <PlaceholderScreen
      title="Home"
      plan="The review queue, this month’s figures and recent records."
      action={{ label: 'New inspection', onPress: () => navigation.navigate('NewInspection') }}
    />
  );
}
const Inspections = placeholder('Inspections', 'Every inspection with filters, and the details of each one.');
const Map = placeholder('Map', 'Damage markers by severity and status, with details and directions.');
const Tasks = placeholder('Tasks', 'Maintenance requests: create them, assign officers and follow progress.');
const More = placeholder('More', 'Reports, your profile and settings.');

export function EngineerTabs() {
  return (
    <Tab.Navigator screenOptions={useTabBarOptions()}>
      <Tab.Screen name="Home" component={Home} options={{ tabBarIcon: tabIcon('home-variant-outline') }} />
      <Tab.Screen name="Inspections" component={Inspections} options={{ tabBarIcon: tabIcon('clipboard-text-outline') }} />
      <Tab.Screen name="Map" component={Map} options={{ tabBarIcon: tabIcon('map-outline') }} />
      <Tab.Screen name="Tasks" component={Tasks} options={{ tabBarIcon: tabIcon('wrench-outline') }} />
      <Tab.Screen name="More" component={More} options={{ tabBarIcon: tabIcon('dots-horizontal') }} />
    </Tab.Navigator>
  );
}
