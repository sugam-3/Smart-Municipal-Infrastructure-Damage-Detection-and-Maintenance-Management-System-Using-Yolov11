import { createNativeStackNavigator } from '@react-navigation/native-stack';

import { DesignReferenceScreen } from '../screens/dev/DesignReferenceScreen';
import { DevStartScreen } from '../screens/dev/DevStartScreen';
import { AdminTabs } from './AdminTabs';
import { EngineerTabs } from './EngineerTabs';
import { OfficerTabs } from './OfficerTabs';
import type { RootStackParamList } from './types';

const Stack = createNativeStackNavigator<RootStackParamList>();

/**
 * For now the app opens on a development screen where a role is chosen.
 * Sign-in replaces it, and the role then comes from the server.
 */
export function RootNavigator() {
  return (
    <Stack.Navigator screenOptions={{ headerShown: false }} initialRouteName="DevStart">
      <Stack.Screen name="DevStart" component={DevStartScreen} />
      <Stack.Screen name="EngineerTabs" component={EngineerTabs} />
      <Stack.Screen name="OfficerTabs" component={OfficerTabs} />
      <Stack.Screen name="AdminTabs" component={AdminTabs} />
      <Stack.Screen name="DesignReference" component={DesignReferenceScreen} />
    </Stack.Navigator>
  );
}
