import type { Inspection } from '../api/types';

export const CATEGORY_OPTIONS: { value: Inspection['category']; label: string }[] = [
  { value: 'road', label: 'Road' },
  { value: 'building', label: 'Building' },
  { value: 'bridge', label: 'Bridge' },
];

export const CATEGORY_LABEL: Record<Inspection['category'], string> = {
  road: 'Road',
  building: 'Building',
  bridge: 'Bridge',
};

export const PRIORITY_LABEL = { low: 'Low', normal: 'Normal', high: 'High', urgent: 'Urgent' } as const;
export const PRIORITY_OPTIONS = (Object.keys(PRIORITY_LABEL) as (keyof typeof PRIORITY_LABEL)[]).map((value) => ({
  value,
  label: PRIORITY_LABEL[value],
}));
/** The priority suggested for an inspection's severity (the server uses the same rule). */
export const PRIORITY_FOR_SEVERITY = { Low: 'low', Medium: 'normal', High: 'high', Critical: 'urgent' } as const;

export const ROLE_LABEL = { engineer: 'Municipal Engineer', officer: 'Maintenance Officer', admin: 'Administrator' } as const;
export const ROLE_OPTIONS = (Object.keys(ROLE_LABEL) as (keyof typeof ROLE_LABEL)[]).map((value) => ({
  value,
  label: ROLE_LABEL[value],
}));

const ACTION: Record<string, string> = {
  login: 'Signed in',
  logout: 'Signed out',
  account_requested: 'Requested an account',
  user_created: 'Created an account',
  user_updated: 'Updated an account',
  password_changed: 'Changed a password',
  profile_updated: 'Updated a profile',
  inspection_created: 'Submitted an inspection',
  inspection_updated: 'Edited an inspection',
  inspection_reviewed: 'Reviewed an inspection',
  inspection_deleted: 'Deleted an inspection',
  detection_run: 'Ran damage detection',
  severity_changed: 'Changed a severity',
  task_created: 'Requested maintenance',
  task_updated: 'Edited a task',
  task_status_changed: 'Changed a task status',
  task_photo_added: 'Added a repair photo',
};

/** An audit entry in plain words, such as "Reviewed an inspection". */
export function describeAction(action: string): string {
  return ACTION[action] ?? action.replace(/_/g, ' ');
}
