import { isAxiosError } from 'axios';
import { Platform } from 'react-native';

import { api } from './client';
import type { Calibration, DetectionResult, Inspection, InspectionSummary, NearbyInspection, PageMeta, SummaryDraft } from './types';

export type PickedPhoto = { uri: string; width: number; height: number; fileName: string };

export type NewInspection = {
  category: 'road' | 'building' | 'bridge';
  latitude: number;
  longitude: number;
  location_source: 'gps' | 'manual';
  gps_accuracy_m?: number | null;
  ward_no?: number;
  address?: string;
  description?: string;
  /** Lets the server recognise a retried upload instead of saving it twice. */
  client_request_id: string;
};

/** Adds the photo to a multipart form the way each platform needs it. */
export async function appendPhoto(form: FormData, photo: PickedPhoto): Promise<void> {
  if (Platform.OS === 'web') {
    form.append('photo', await (await fetch(photo.uri)).blob(), photo.fileName);
  } else {
    // React Native reads the file from its address when the request is sent.
    form.append('photo', { uri: photo.uri, name: photo.fileName, type: 'image/jpeg' } as unknown as Blob);
  }
}

/** The photo travels with the form fields in one multipart request. */
export async function createInspection(
  input: NewInspection,
  photo: PickedPhoto,
  onProgress?: (percent: number) => void,
): Promise<Inspection> {
  const form = new FormData();
  for (const [key, value] of Object.entries(input)) {
    if (value !== undefined && value !== null) form.append(key, String(value));
  }
  await appendPhoto(form, photo);

  const response = await api.post<{ data: Inspection }>('/inspections', form, {
    headers: Platform.OS === 'web' ? undefined : { 'Content-Type': 'multipart/form-data' },
    timeout: 60000, // a photo over mobile data can take a while
    onUploadProgress: (event) => {
      if (onProgress && event.total) onProgress(Math.round((event.loaded / event.total) * 100));
    },
  });
  return response.data.data;
}

export async function getInspection(id: number): Promise<Inspection> {
  const response = await api.get<{ data: Inspection }>(`/inspections/${id}`);
  return response.data.data;
}

/** The latest detection result, or null when detection has not run yet. */
export async function getDetections(id: number): Promise<DetectionResult | null> {
  try {
    const response = await api.get<{ data: DetectionResult }>(`/inspections/${id}/detections`);
    return response.data.data;
  } catch (error) {
    if (isAxiosError(error) && error.response?.data?.error?.code === 'no_detection') return null;
    throw error;
  }
}

export async function retryDetection(id: number): Promise<void> {
  await api.post(`/inspections/${id}/detect`);
}

export async function changeSeverity(detectionId: number, severity: string, reason: string): Promise<void> {
  await api.patch(`/detections/${detectionId}/severity`, { severity, reason });
}

export async function reviewInspection(
  id: number,
  outcome: 'maintenance_required' | 'no_action',
  remarks?: string,
): Promise<Inspection> {
  const response = await api.patch<{ data: Inspection }>(`/inspections/${id}/review`, { outcome, remarks });
  return response.data.data;
}

export type InspectionFilters = {
  status?: Inspection['status'];
  severity?: 'Low' | 'Medium' | 'High' | 'Critical';
  mine?: boolean;
  q?: string;
};

/** One page of inspections, newest first. */
export async function listInspections(
  filters: InspectionFilters,
  page: number,
): Promise<{ items: InspectionSummary[]; meta: PageMeta }> {
  const params: Record<string, string | number | boolean> = { page, per_page: 20 };
  if (filters.status) params.status = filters.status;
  if (filters.severity) params.severity = filters.severity;
  if (filters.mine) params.mine = true;
  if (filters.q) params.q = filters.q;
  const response = await api.get<{ data: InspectionSummary[]; meta: PageMeta }>('/inspections', { params });
  return { items: response.data.data, meta: response.data.meta };
}

/** Inspections of the same kind already recorded within the duplicate radius of a point. */
export async function findNearby(
  latitude: number,
  longitude: number,
  category: Inspection['category'] | null,
  excludeId?: number,
): Promise<NearbyInspection[]> {
  const response = await api.get<{ data: NearbyInspection[] }>('/inspections/nearby', {
    params: { latitude, longitude, category: category ?? undefined, exclude_id: excludeId },
  });
  return response.data.data;
}

export type ScaleMarks = { x1: number; y1: number; x2: number; y2: number; length_mm: number };

/** Saves the scale: two points on the photo that are length_mm apart in real life. */
export async function setScale(id: number, marks: ScaleMarks): Promise<Calibration | null> {
  const response = await api.put<{ data: Inspection }>(`/inspections/${id}/calibration`, marks);
  return response.data.data.calibration;
}

export async function clearScale(id: number): Promise<void> {
  await api.delete(`/inspections/${id}/calibration`);
}

/** Looks up roads and schools or hospitals near the damage (OpenStreetMap, via the server). */
export async function fetchContext(id: number): Promise<void> {
  await api.post(`/inspections/${id}/context`);
}

/** A draft summary to edit. Nothing is saved until saveSummary. */
export async function draftSummary(id: number): Promise<SummaryDraft> {
  const response = await api.post<{ data: SummaryDraft }>(`/inspections/${id}/summary/draft`);
  return response.data.data;
}

export async function saveSummary(
  id: number,
  text: string,
  source: 'template' | 'gemini' | 'written',
): Promise<void> {
  await api.put(`/inspections/${id}/summary`, { text, source });
}
