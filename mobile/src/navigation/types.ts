export type RootStackParamList = {
  // Signed out
  Login: undefined;
  Register: undefined;
  PendingApproval: { reason: 'registered' | 'pending' };
  DesignReference: undefined;
  // Signed in, one set of tabs per role
  EngineerTabs: undefined;
  OfficerTabs: undefined;
  AdminTabs: undefined;
  NewInspection: undefined;
  InspectionDetail: { id: number; justSaved?: boolean };
};

export type EngineerTabParamList = {
  Home: undefined;
  Inspections: undefined;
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
  Users: undefined;
  Records: undefined;
  Analytics: undefined;
};
