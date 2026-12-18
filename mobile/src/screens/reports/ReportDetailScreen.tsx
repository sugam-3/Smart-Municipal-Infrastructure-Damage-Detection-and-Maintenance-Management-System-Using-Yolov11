import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { parseApiError } from '../../api/errors';
import { getReport, listReportVersions } from '../../api/reports';
import type { ReportDetail, ReportSummary } from '../../api/types';
import { AppText, Button, FormMessage, ListRow, Screen, ScreenHeader, SectionHeader, SeverityIndicator } from '../../components';
import { CATEGORY_LABEL } from '../../inspections/labels';
import type { RootStackParamList } from '../../navigation/types';
import { openReportPdf } from '../../reports/openPdf';
import { colors, spacing } from '../../theme';
import { formatDateTime } from '../../utils/format';

type Nav = NativeStackNavigationProp<RootStackParamList, 'ReportDetail'>;

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <View style={styles.fact}>
      <AppText variant="meta" color="textSecondary">
        {label}
      </AppText>
      {children}
    </View>
  );
}

/** One saved report version: what was found, what the engineer decided, and the PDF. */
export function ReportDetailScreen() {
  const navigation = useNavigation<Nav>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'ReportDetail'>>();
  const [report, setReport] = useState<ReportDetail | null>(null);
  const [versions, setVersions] = useState<ReportSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [pdfError, setPdfError] = useState<string | null>(null);
  const [opening, setOpening] = useState(false);

  useEffect(() => {
    setReport(null);
    (async () => {
      try {
        const loaded = await getReport(params.id);
        setReport(loaded);
        setVersions(await listReportVersions(loaded.inspection_id));
        setError(null);
      } catch (failure) {
        setError(parseApiError(failure).message);
      }
    })();
  }, [params.id]);

  const openPdf = async () => {
    if (!report) return;
    setOpening(true);
    setPdfError(await openReportPdf(report.id, `${report.reference_code}-v${report.version}.pdf`));
    setOpening(false);
  };

  const snap = report?.snapshot;
  const detection = snap?.detection;

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="Report" subtitle={report ? `${report.reference_code}, version ${report.version}` : undefined} onBack={() => navigation.goBack()} />
      {!report && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
      {error && (
        <View style={styles.gap}>
          <FormMessage tone="error" message={error} />
        </View>
      )}

      {report && snap && (
        <>
          <View style={styles.gap}>
            <Button label="Open PDF" icon="file-pdf-box" fullWidth onPress={openPdf} loading={opening} />
            {pdfError && <FormMessage tone="error" message={pdfError} />}
            <AppText variant="meta" color="textSecondary">
              The PDF opens in your phone's share menu, where you can view it, save it or send it. Text in Nepali cannot be shown in the PDF yet.
            </AppText>
          </View>

          {report.is_simulated && (
            <View style={styles.gap}>
              <FormMessage tone="info" message="Simulated detection. This report holds test data, not results from the trained model." />
            </View>
          )}

          <SectionHeader label="Inspection" />
          <ListRow
            title={snap.inspection_code}
            mono
            meta={`${CATEGORY_LABEL[snap.category]}${snap.location.address ? ` · ${snap.location.address}` : ''}${
              snap.location.ward_no !== null ? ` · Ward ${snap.location.ward_no}` : ''
            }`}
            right={snap.overall_severity ? <SeverityIndicator severity={snap.overall_severity} /> : undefined}
            onPress={() => navigation.navigate('InspectionDetail', { id: report.inspection_id })}
          />
          <Fact label={snap.location.source === 'gps' ? 'Location (GPS)' : 'Location (entered manually)'}>
            <AppText variant="code">
              {snap.location.latitude.toFixed(6)}, {snap.location.longitude.toFixed(6)}
            </AppText>
          </Fact>
          <Fact label="Captured">
            <AppText>
              {formatDateTime(snap.captured_at)}
              {snap.engineer ? `, ${snap.engineer.full_name}` : ''}
            </AppText>
          </Fact>
          {snap.description ? (
            <Fact label="Notes">
              <AppText>{snap.description}</AppText>
            </Fact>
          ) : null}

          <SectionHeader label="Detection" />
          {!detection ? (
            <View style={styles.gap}>
              <AppText color="textSecondary">Detection had not run when this report was saved.</AppText>
            </View>
          ) : detection.detections.length === 0 ? (
            <View style={styles.gap}>
              <AppText variant="heading">No damage detected</AppText>
            </View>
          ) : (
            detection.detections.map((d, index) => (
              <View key={d.id} style={styles.fact}>
                <View style={styles.line}>
                  <AppText>
                    {index + 1}. {d.class_name}
                  </AppText>
                  <SeverityIndicator severity={d.severity} />
                </View>
                <AppText variant="meta" color="textSecondary">
                  Confidence {Math.round(d.confidence * 100)}%
                  {d.severity_source === 'engineer' ? `. Changed from ${d.system_severity} by the engineer` : ''}
                </AppText>
                {d.changes.map((change, i) => (
                  <AppText key={i} variant="meta" color="textSecondary">
                    {change.old_severity} to {change.new_severity}: {change.reason}
                    {change.by ? ` (${change.by.full_name})` : ''}
                  </AppText>
                ))}
              </View>
            ))
          )}

          <SectionHeader label="Review" />
          {snap.review ? (
            <View>
              <Fact label="Outcome">
                <AppText>{snap.review.outcome === 'maintenance_required' ? 'Repair needed' : 'No action needed'}</AppText>
              </Fact>
              {snap.review.remarks ? (
                <Fact label="Remarks">
                  <AppText>{snap.review.remarks}</AppText>
                </Fact>
              ) : null}
              <Fact label="Reviewed by">
                <AppText>
                  {snap.review.reviewer?.full_name}
                  {snap.review.reviewed_at ? `, ${formatDateTime(snap.review.reviewed_at)}` : ''}
                </AppText>
              </Fact>
            </View>
          ) : (
            <View style={styles.gap}>
              <AppText color="textSecondary">The inspection had not been reviewed when this version was saved.</AppText>
            </View>
          )}

          {versions.length > 1 && (
            <>
              <SectionHeader label="Versions" />
              {versions.map((v) => (
                <ListRow
                  key={v.id}
                  title={`Version ${v.version}${v.id === report.id ? ' (this one)' : ''}`}
                  meta={formatDateTime(v.created_at)}
                  onPress={v.id === report.id ? undefined : () => navigation.replace('ReportDetail', { id: v.id })}
                />
              ))}
            </>
          )}

          <SectionHeader label="Saved" />
          <Fact label="Generated">
            <AppText>
              {formatDateTime(report.created_at)}
              {report.generated_by ? `, ${report.generated_by.full_name}` : ''}
            </AppText>
          </Fact>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  gap: { gap: spacing.md, paddingTop: spacing.md },
  wait: { marginTop: spacing.xl },
  line: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  fact: {
    gap: 2,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
});
