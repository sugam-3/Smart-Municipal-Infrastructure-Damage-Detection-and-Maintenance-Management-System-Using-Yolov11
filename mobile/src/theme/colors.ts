/** Every colour in the app comes from here. Nothing else uses a hex value. */
export const colors = {
  primary: '#173A5E',
  secondary: '#4A6078',
  accent: '#0B6E69',
  background: '#F3F4F1',
  surface: '#FFFFFF',
  textPrimary: '#14202B',
  textSecondary: '#56636F',
  border: '#D5D9D4',
  success: '#2E6B45',
  warning: '#8A5A00',
  error: '#B3261E',
  onPrimary: '#FFFFFF',
  /** The dimmed backdrop behind a sheet. */
  scrim: 'rgba(20, 32, 43, 0.5)',
} as const;

export type ColorName = keyof typeof colors;

export const severityColors = {
  Low: '#4A6572',
  Medium: '#8A5A00',
  High: '#B4470E',
  Critical: '#8E1B1B',
} as const;

export const SEVERITIES = ['Low', 'Medium', 'High', 'Critical'] as const;
export type Severity = (typeof SEVERITIES)[number];
