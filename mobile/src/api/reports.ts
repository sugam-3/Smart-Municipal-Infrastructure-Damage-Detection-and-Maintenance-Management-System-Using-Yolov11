import { api } from './client';
import type { PageMeta, ReportDetail, ReportSummary } from './types';

/** The newest report of each inspection. */
export async function listReports(_filters: object, page: number): Promise<{ items: ReportSummary[]; meta: PageMeta }> {
  const response = await api.get<{ data: ReportSummary[]; meta: PageMeta }>('/reports', { params: { page, per_page: 20 } });
  return { items: response.data.data, meta: response.data.meta };
}

/** Every version of one inspection's report, newest first. */
export async function listReportVersions(inspectionId: number): Promise<ReportSummary[]> {
  const response = await api.get<{ data: ReportSummary[] }>('/reports', {
    params: { inspection_id: inspectionId, per_page: 50 },
  });
  return response.data.data;
}

export async function getReport(id: number): Promise<ReportDetail> {
  return (await api.get<{ data: ReportDetail }>(`/reports/${id}`)).data.data;
}
