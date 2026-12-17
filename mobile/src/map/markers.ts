import type { MapLocation } from '../api/types';
import { colors, severityColors } from '../theme';
import type { MapMarker } from './protocol';

const LETTER = { Low: 'L', Medium: 'M', High: 'H', Critical: 'C' } as const;

/** A marker is coloured by severity and carries its first letter, so colour is never the only clue. */
export function toMarker(location: MapLocation): MapMarker {
  const severity = location.overall_severity;
  return {
    id: location.id,
    lat: location.latitude,
    lng: location.longitude,
    color: severity ? severityColors[severity] : colors.textSecondary,
    letter: severity ? LETTER[severity] : '–',
  };
}
