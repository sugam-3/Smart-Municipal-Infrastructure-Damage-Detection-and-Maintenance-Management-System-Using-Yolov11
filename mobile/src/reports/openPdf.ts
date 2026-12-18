import { Platform } from 'react-native';

import { getAuthToken, serverUrl } from '../api/client';

/**
 * Downloads a report as a PDF and hands it to the phone.
 * The request carries the sign-in token, so the file is never reachable by link.
 * Returns an error message, or null when it worked.
 */
export async function openReportPdf(reportId: number, fileName: string): Promise<string | null> {
  const url = serverUrl(`/api/reports/${reportId}/pdf`);
  const headers = { Authorization: `Bearer ${getAuthToken()}` };
  try {
    if (Platform.OS === 'web') {
      const response = await fetch(url, { headers });
      if (!response.ok) return 'The report could not be downloaded.';
      window.open(URL.createObjectURL(await response.blob()), '_blank');
      return null;
    }
    // Loaded only on the phone: these modules do nothing in a browser.
    const { File, Paths } = await import('expo-file-system');
    const Sharing = await import('expo-sharing');
    const target = new File(Paths.cache, fileName);
    if (target.exists) target.delete();
    const saved = await File.downloadFileAsync(url, target, { headers });
    if (!(await Sharing.isAvailableAsync())) return 'This phone cannot open or share files from the app.';
    await Sharing.shareAsync(saved.uri, { mimeType: 'application/pdf', UTI: 'com.adobe.pdf', dialogTitle: fileName });
    return null;
  } catch {
    return 'The report could not be downloaded. Check your connection and try again.';
  }
}
