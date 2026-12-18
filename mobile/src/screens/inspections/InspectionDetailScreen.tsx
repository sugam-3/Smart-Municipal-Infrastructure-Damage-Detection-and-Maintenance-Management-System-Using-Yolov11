import { useFocusEffect, useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { useAuth } from '../../auth/AuthContext';
import { parseApiError } from '../../api/errors';
import { listReportVersions } from '../../api/reports';
import { getDetections, getInspection, retryDetection, reviewInspection } from '../../api/inspections';
import type { DetectionResult, Inspection, ReportSummary } from '../../api/types';
import {
  AppText,
  Button,
  FormMessage,
  ListRow,
  Screen,
  ScreenHeader,
  SectionHeader,
  SegmentedControl,
  SeverityIndicator,
  StatusLabel,
  TextField,
} from '../../components';
import { CATEGORY_LABEL } from '../../inspections/labels';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';
import { confirm } from '../../utils/confirm';
import { formatDateTime } from '../../utils/format';
import { DetectionPhoto } from './parts/DetectionPhoto';
import { SeveritySheet } from './parts/SeveritySheet';

type Nav = NativeStackNavigationProp<RootStackParamList, 'InspectionDetail'>;
type Outcome = 'maintenance_required' | 'no_action';

const OUTCOME_LABEL: Record<Outcome, string> = {
  maintenance_required: 'Repair needed',
  no_action: 'No action needed',
};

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

/** One inspection: photo with detections, severity changes, the review decision and the record facts. */
export function InspectionDetailScreen() {
  const navigation = useNavigation<Nav>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'InspectionDetail'>>();
  const { state: auth } = useAuth();
  const isEngineer = auth.status === 'signedIn' && auth.user.role === 'engineer';
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [result, setResult] = useState<DetectionResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);

  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [remarks, setRemarks] = useState('');
  const [outcomeError, setOutcomeError] = useState<string | null>(null);
  const [remarksError, setRemarksError] = useState<string | null>(null);
  const [reviewBusy, setReviewBusy] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [retryBusy, setRetryBusy] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const record = await getInspection(params.id);
      setInspection(record);
      setResult(await getDetections(params.id));
      setReports(await listReportVersions(params.id).catch(() => []));
    } catch (failure) {
      setError(parseApiError(failure).message);
    }
  }, [params.id]);

  // Reload on coming back, because a task may have been created or changed meanwhile.
  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const photo = inspection?.images.find((image) => image.kind === 'inspection') ?? null;
  const detections = result?.detections ?? [];
  const editing = detections.find((d) => d.id === editingId) ?? null;
  const canChangeSeverity = !!inspection?.can_review;

  const submitReview = async () => {
    if (!inspection) return;
    let blocked = false;
    if (!outcome) {
      setOutcomeError('Choose the outcome of this inspection.');
      blocked = true;
    }
    if (outcome === 'no_action' && remarks.trim().length < 3) {
      setRemarksError('Say why no action is needed.');
      blocked = true;
    }
    if (blocked || !outcome) return;
    const ok = await confirm(
      'Save review?',
      'A reviewed inspection is locked. Severity and details can no longer be changed.',
      'Save review',
    );
    if (!ok) return;
    setReviewBusy(true);
    setReviewError(null);
    try {
      await reviewInspection(inspection.id, outcome, remarks.trim() || undefined);
      await load();
    } catch (failure) {
      setReviewError(parseApiError(failure).message);
    } finally {
      setReviewBusy(false);
    }
  };

  const retry = async () => {
    if (!inspection) return;
    setRetryBusy(true);
    try {
      await retryDetection(inspection.id);
      await load();
    } catch (failure) {
      setError(parseApiError(failure).message);
    } finally {
      setRetryBusy(false);
    }
  };

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader
        title="Inspection"
        subtitle={inspection?.reference_code}
        onBack={params.justSaved ? undefined : () => navigation.goBack()}
      />
      {params.justSaved && (
        <View style={styles.gap}>
          <FormMessage tone="info" message="Inspection saved. Check the detection below and review it." />
        </View>
      )}
      {!inspection && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
      {error && (
        <View style={styles.gap}>
          <FormMessage tone="error" message={error} />
          <Button label="Try again" variant="secondary" onPress={load} />
        </View>
      )}

      {inspection && (
        <>
          <View style={styles.summary}>
            <StatusLabel kind="inspection" status={inspection.status} />
            <AppText variant="meta" color="textSecondary">
              {CATEGORY_LABEL[inspection.category]}
            </AppText>
            <View style={styles.grow} />
            {inspection.detection_status === 'damage_found' && (
              <SeverityIndicator severity={inspection.overall_severity} />
            )}
          </View>

          {photo && (
            <View style={styles.photo}>
              <DetectionPhoto
                imagePath={photo.url}
                width={result?.image.width ?? photo.width}
                height={result?.image.height ?? photo.height}
                detections={detections}
                selectedId={selectedId}
                onSelect={setSelectedId}
              />
            </View>
          )}

          <SectionHeader label="Detection" />
          <View style={styles.gap}>
            {inspection.detection_status === 'failed' ? (
              <>
                <FormMessage tone="error" message="Damage detection failed. The photo and details are saved." />
                {inspection.can_edit && (
                  <Button label="Retry detection" variant="secondary" icon="refresh" onPress={retry} loading={retryBusy} />
                )}
              </>
            ) : !result ? (
              <>
                <AppText color="textSecondary">Detection has not finished yet.</AppText>
                <Button label="Refresh" variant="secondary" icon="refresh" onPress={load} />
              </>
            ) : detections.length === 0 ? (
              <AppText variant="heading">No damage detected</AppText>
            ) : (
              <AppText variant="heading">
                {detections.length} {detections.length === 1 ? 'detection' : 'detections'}
              </AppText>
            )}
            {result?.is_simulated && (
              <AppText variant="meta" color="textSecondary">
                Simulated detection: this result is test data, not from the trained model.
              </AppText>
            )}
          </View>

          {detections.map((d, index) => (
            <ListRow
              key={d.id}
              title={`${index + 1}. ${d.class_name}`}
              meta={
                `Confidence ${Math.round(d.confidence * 100)}%` +
                (d.severity_source === 'engineer' ? `. Changed by engineer (rules gave ${d.system_severity})` : '')
              }
              right={<SeverityIndicator severity={d.severity} />}
              onPress={canChangeSeverity ? () => setEditingId(d.id) : () => setSelectedId(d.id)}
            />
          ))}
          {canChangeSeverity && detections.length > 0 && (
            <AppText variant="meta" color="textSecondary" style={styles.hint}>
              Tap a detection to change its severity.
            </AppText>
          )}

          <SectionHeader label="Review" />
          {inspection.status === 'reviewed' && inspection.review_outcome ? (
            <View>
              <Fact label="Outcome">
                <AppText>{OUTCOME_LABEL[inspection.review_outcome]}</AppText>
              </Fact>
              {inspection.review_remarks ? (
                <Fact label="Remarks">
                  <AppText>{inspection.review_remarks}</AppText>
                </Fact>
              ) : null}
              <Fact label="Reviewed by">
                <AppText>
                  {inspection.reviewer?.full_name}
                  {inspection.reviewed_at ? `, ${formatDateTime(inspection.reviewed_at)}` : ''}
                </AppText>
              </Fact>
            </View>
          ) : inspection.can_review ? (
            <View style={styles.gap}>
              <SegmentedControl<Outcome>
                label="Outcome"
                options={[
                  { value: 'maintenance_required', label: OUTCOME_LABEL.maintenance_required },
                  { value: 'no_action', label: OUTCOME_LABEL.no_action },
                ]}
                value={outcome}
                onChange={(value) => {
                  setOutcome(value);
                  setOutcomeError(null);
                }}
                error={outcomeError}
              />
              <TextField
                label={outcome === 'no_action' ? 'Remarks (required)' : 'Remarks (optional)'}
                value={remarks}
                onChangeText={(text) => {
                  setRemarks(text);
                  setRemarksError(null);
                }}
                multiline
                maxLength={1000}
                error={remarksError}
              />
              {reviewError && <FormMessage tone="error" message={reviewError} />}
              <Button label="Save review" onPress={submitReview} loading={reviewBusy} fullWidth />
            </View>
          ) : (
            <View style={styles.gap}>
              <AppText color="textSecondary">
                {inspection.status === 'completed'
                  ? 'Waiting for the inspecting engineer to review this record.'
                  : 'This record cannot be reviewed yet.'}
              </AppText>
            </View>
          )}

          <SectionHeader label="Details" />
          <Fact label={inspection.location_source === 'gps' ? 'Location (GPS)' : 'Location (entered manually)'}>
            <AppText variant="code">
              {inspection.latitude.toFixed(6)}, {inspection.longitude.toFixed(6)}
            </AppText>
            {inspection.gps_accuracy_m !== null && (
              <AppText variant="meta" color="textSecondary">
                Accuracy about {Math.round(inspection.gps_accuracy_m)} m
              </AppText>
            )}
          </Fact>
          {inspection.ward_no !== null && (
            <Fact label="Ward">
              <AppText>{inspection.ward_no}</AppText>
            </Fact>
          )}
          {inspection.address ? (
            <Fact label="Address">
              <AppText>{inspection.address}</AppText>
            </Fact>
          ) : null}
          {inspection.description ? (
            <Fact label="Notes">
              <AppText>{inspection.description}</AppText>
            </Fact>
          ) : null}
          <Fact label="Captured">
            <AppText>{formatDateTime(inspection.captured_at)}</AppText>
          </Fact>
          <Fact label="Engineer">
            <AppText>{inspection.engineer.full_name}</AppText>
          </Fact>

          {reports.length > 0 && (
            <>
              <SectionHeader label="Report" />
              <ListRow
                title={`${reports[0].reference_code}, version ${reports[0].version}`}
                meta={reports.length > 1 ? `${reports.length} versions saved. Open the newest.` : 'Open the saved report and its PDF'}
                icon="file-document-outline"
                onPress={() => navigation.navigate('ReportDetail', { id: reports[0].id })}
              />
            </>
          )}

          <SectionHeader label="Maintenance" />
          {inspection.tasks.map((task) => (
            <ListRow
              key={task.id}
              title={task.reference_code}
              mono
              right={<StatusLabel kind="task" status={task.status} />}
              onPress={() => navigation.navigate('TaskDetail', { id: task.id })}
            />
          ))}
          {(() => {
            const open = inspection.tasks.some((t) => ['pending', 'assigned', 'in_progress'].includes(t.status));
            if (open) return null;
            if (inspection.status === 'reviewed' && inspection.review_outcome === 'maintenance_required') {
              return (
                <View style={styles.gap}>
                  {inspection.tasks.length === 0 && (
                    <AppText color="textSecondary">This inspection needs repair, but no request has been made.</AppText>
                  )}
                  {isEngineer && (
                    <Button
                      label="Request maintenance"
                      icon="wrench-outline"
                      fullWidth
                      onPress={() => navigation.navigate('TaskForm', { inspectionId: inspection.id })}
                    />
                  )}
                </View>
              );
            }
            if (inspection.tasks.length > 0) return null;
            return (
              <View style={styles.gap}>
                <AppText color="textSecondary">
                  {inspection.status === 'reviewed'
                    ? 'This inspection was closed without repair.'
                    : 'Maintenance can be requested after the inspection is reviewed as "Repair needed".'}
                </AppText>
              </View>
            );
          })()}
        </>
      )}

      {params.justSaved && (
        <View style={styles.actions}>
          <Button label="New inspection" variant="secondary" icon="plus" fullWidth onPress={() => navigation.replace('NewInspection')} />
          <Button label="Done" variant="quiet" onPress={() => navigation.popToTop()} />
        </View>
      )}

      <SeveritySheet
        detection={editing}
        number={editing ? detections.findIndex((d) => d.id === editing.id) + 1 : 0}
        onClose={() => setEditingId(null)}
        onSaved={() => {
          setEditingId(null);
          void load();
        }}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  gap: { gap: spacing.md, paddingTop: spacing.md },
  wait: { marginTop: spacing.xl },
  summary: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingVertical: spacing.md },
  grow: { flex: 1 },
  photo: { marginTop: spacing.xs },
  hint: { paddingTop: spacing.sm },
  fact: {
    gap: 2,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  actions: { gap: spacing.sm, marginTop: spacing.xl },
});
