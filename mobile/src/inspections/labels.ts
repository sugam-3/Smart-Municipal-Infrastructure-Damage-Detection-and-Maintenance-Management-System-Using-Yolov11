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
