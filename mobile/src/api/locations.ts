import { api } from './client';
import type { Bounds } from '../map/protocol';
import type { MapLocation } from './types';

export type LocationFilters = {
  severity?: 'Low' | 'Medium' | 'High' | 'Critical';
  status?: 'completed' | 'reviewed' | 'failed';
};

export type LocationResult = {
  items: MapLocation[];
  meta: { returned: number; total: number; truncated: boolean };
};

/** Inspection markers, optionally only those inside the visible part of the map. */
export async function getLocations(filters: LocationFilters, bounds?: Bounds): Promise<LocationResult> {
  const params: Record<string, string | number> = { limit: 1000 };
  if (filters.severity) params.severity = filters.severity;
  if (filters.status) params.status = filters.status;
  if (bounds) {
    params.min_lat = bounds.minLat;
    params.min_lng = bounds.minLng;
    params.max_lat = bounds.maxLat;
    params.max_lng = bounds.maxLng;
  }
  const response = await api.get<{ data: MapLocation[]; meta: LocationResult['meta'] }>('/locations', { params });
  return { items: response.data.data, meta: response.data.meta };
}
