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
