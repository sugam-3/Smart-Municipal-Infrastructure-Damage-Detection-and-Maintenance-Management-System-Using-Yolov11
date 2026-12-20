import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { ActivityIndicator, View } from 'react-native';

import { useAuth } from '../auth/AuthContext';
import { LoginScreen } from '../screens/auth/LoginScreen';
import { PendingApprovalScreen } from '../screens/auth/PendingApprovalScreen';
import { RegisterScreen } from '../screens/auth/RegisterScreen';
import { ProfileScreen } from '../screens/profile/ProfileScreen';
import { ReportDetailScreen } from '../screens/reports/ReportDetailScreen';
import { ReportsScreen } from '../screens/reports/ReportsScreen';
import { AuditLogScreen } from '../screens/admin/AuditLogScreen';
import { UserDetailScreen } from '../screens/admin/UserDetailScreen';
import { TaskDetailScreen } from '../screens/tasks/TaskDetailScreen';
import { TaskFormScreen } from '../screens/tasks/TaskFormScreen';
import { PickLocationScreen } from '../screens/map/PickLocationScreen';
import { InspectionDetailScreen } from '../screens/inspections/InspectionDetailScreen';
import { ScaleScreen } from '../screens/inspections/ScaleScreen';
import { NewInspectionScreen } from '../screens/inspections/NewInspectionScreen';
import { DesignReferenceScreen } from '../screens/dev/DesignReferenceScreen';
import { UnreachableScreen } from '../screens/UnreachableScreen';
import { colors } from '../theme';
import { AdminTabs } from './AdminTabs';
import { EngineerTabs } from './EngineerTabs';
import { OfficerTabs } from './OfficerTabs';
import type { RootStackParamList } from './types';

const Stack = createNativeStackNavigator<RootStackParamList>();

/** What the user sees depends on their session, and then on their role. */
export function RootNavigator() {
  const { state } = useAuth();

  if (state.status === 'loading') {
    return (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.background }}>
        <ActivityIndicator color={colors.primary} />
      </View>
    );
  }
  if (state.status === 'unreachable') return <UnreachableScreen />;

  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      {state.status === 'signedOut' ? (
        <>
          <Stack.Screen name="Login" component={LoginScreen} />
          <Stack.Screen name="Register" component={RegisterScreen} />
          <Stack.Screen name="PendingApproval" component={PendingApprovalScreen} initialParams={{ reason: 'pending' }} />
          <Stack.Screen name="DesignReference" component={DesignReferenceScreen} />
        </>
      ) : state.user.role === 'engineer' ? (
        <>
          <Stack.Screen name="EngineerTabs" component={EngineerTabs} />
          <Stack.Screen name="NewInspection" component={NewInspectionScreen} />
          <Stack.Screen name="PickLocation" component={PickLocationScreen} />
          <Stack.Screen name="InspectionDetail" component={InspectionDetailScreen} />
          <Stack.Screen name="SetScale" component={ScaleScreen} />
          <Stack.Screen name="TaskDetail" component={TaskDetailScreen} />
          <Stack.Screen name="TaskForm" component={TaskFormScreen} />
          <Stack.Screen name="ReportDetail" component={ReportDetailScreen} />
          <Stack.Screen name="Reports" component={ReportsScreen} />
          <Stack.Screen name="Profile" component={ProfileScreen} />
        </>
      ) : state.user.role === 'officer' ? (
        <>
          <Stack.Screen name="OfficerTabs" component={OfficerTabs} />
          <Stack.Screen name="TaskDetail" component={TaskDetailScreen} />
          <Stack.Screen name="InspectionDetail" component={InspectionDetailScreen} />
          <Stack.Screen name="ReportDetail" component={ReportDetailScreen} />
        </>
      ) : (
        <>
          <Stack.Screen name="AdminTabs" component={AdminTabs} />
          <Stack.Screen name="UserDetail" component={UserDetailScreen} />
          <Stack.Screen name="AuditLog" component={AuditLogScreen} />
          <Stack.Screen name="InspectionDetail" component={InspectionDetailScreen} />
          <Stack.Screen name="SetScale" component={ScaleScreen} />
          <Stack.Screen name="TaskDetail" component={TaskDetailScreen} />
          <Stack.Screen name="TaskForm" component={TaskFormScreen} />
          <Stack.Screen name="ReportDetail" component={ReportDetailScreen} />
          <Stack.Screen name="Profile" component={ProfileScreen} />
        </>
      )}
    </Stack.Navigator>
  );
}
