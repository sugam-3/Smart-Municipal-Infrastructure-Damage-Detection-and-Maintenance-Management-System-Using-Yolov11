export type RootStackParamList = {
  // Signed out
  Login: undefined;
  Register: undefined;
  PendingApproval: { reason: 'registered' | 'pending' };
  DesignReference: undefined;
  // Signed in, one set of tabs per role
  EngineerTabs: import('@react-navigation/native').NavigatorScreenParams<EngineerTabParamList> | undefined;
  OfficerTabs: undefined;
  AdminTabs: import('@react-navigation/native').NavigatorScreenParams<AdminTabParamList> | undefined;
  NewInspection: { picked?: { latitude: number; longitude: number } } | undefined;
  PickLocation: { latitude?: number; longitude?: number } | undefined;
  InspectionDetail: { id: number; justSaved?: boolean };
  SetScale: { id: number };
  TaskDetail: { id: number };
  UserDetail: { id: number };
  Reports: undefined;
  ReportDetail: { id: number };
  Profile: undefined;
  AuditLog: undefined;
  /** Create a request for an inspection, or edit an existing task. */
  TaskForm: { inspectionId: number } | { taskId: number };
};

export type EngineerTabParamList = {
  Home: undefined;
  Inspections: { status?: 'completed' | 'reviewed' | 'failed' } | undefined;
  Map: undefined;
  Tasks: undefined;
  More: undefined;
};

export type OfficerTabParamList = {
  Tasks: undefined;
  Completed: undefined;
  Profile: undefined;
};

export type AdminTabParamList = {
  Overview: undefined;
  Users: { status?: 'pending' } | undefined;
  Records: undefined;
  Analytics: undefined;
};
