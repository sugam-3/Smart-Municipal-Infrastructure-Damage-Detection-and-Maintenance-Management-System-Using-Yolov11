import { useFocusEffect, useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { parseApiError } from '../../api/errors';
import type { PickedPhoto } from '../../api/inspections';
import { addTaskPhoto, changeTaskStatus, getTask, updateTask, verifyTask } from '../../api/tasks';
import type { Officer, TaskDetail } from '../../api/types';
import {
  AppText,
  AuthImage,
  Button,
  FormMessage,
  ListRow,
  Screen,
  ScreenHeader,
  SectionHeader,
  StatusLabel,
  TextField,
  TextSheet,
} from '../../components';
import { CATEGORY_LABEL, PRIORITY_LABEL } from '../../inspections/labels';
import { choosePhoto, takePhoto, type PhotoResult } from '../../inspections/photo';
import { readCurrentFix } from '../../location/useCurrentLocation';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';
import { confirm } from '../../utils/confirm';
import { formatDateTime, formatDay, isOverdue } from '../../utils/format';
import { OfficerSheet } from './parts/OfficerSheet';

type Nav = NativeStackNavigationProp<RootStackParamList, 'TaskDetail'>;
const MAX_PHOTOS = 5;

const STATUS_WORD: Record<string, string> = {
  pending: 'Created',
  assigned: 'Assigned',
  in_progress: 'Started',
  completed: 'Completed',
  cancelled: 'Cancelled',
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

/** One maintenance task. What can be done here depends on the person's role and the task's state. */
export function TaskDetailScreen() {
  const navigation = useNavigation<Nav>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'TaskDetail'>>();
  const [task, setTask] = useState<TaskDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [remarks, setRemarks] = useState('');
  const [remarksError, setRemarksError] = useState<string | null>(null);
  const [officerOpen, setOfficerOpen] = useState(false);
  const [cancelOpen, setCancelOpen] = useState(false);

  const load = useCallback(async () => {
    try {
      setTask(await getTask(params.id));
      setError(null);
    } catch (failure) {
      setError(parseApiError(failure).message);
    }
  }, [params.id]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  /** Runs one action, keeps the result, shows the server's reason if it refuses. */
  async function act(name: string, run: () => Promise<TaskDetail>) {
    setBusy(name);
    setActionError(null);
    try {
      setTask(await run());
      return true;
    } catch (failure) {
      const parsed = parseApiError(failure);
      setActionError(parsed.fields?.repair_remarks?.[0] ?? parsed.message);
      return false;
    } finally {
      setBusy(null);
    }
  }

  const can = (action: string) => task?.allowed_actions.includes(action) ?? false;
  const repairPhotos = task?.images.filter((i) => i.kind === 'post_repair') ?? [];

  const start = async () => {
    if (!task) return;
    if (await confirm('Start work?', 'The task will show as in progress for the engineer.', 'Start work')) {
      await act('start', () => changeTaskStatus(task.id, 'in_progress'));
    }
  };

  const addPhoto = async (pick: () => Promise<PhotoResult>) => {
    if (!task) return;
    const result = await pick();
    if (result.error) setActionError(result.error);
    if (result.photo) {
      const photo: PickedPhoto = result.photo;
      const place = await readCurrentFix(); // lets the server check the photo was taken at the damage
      await act('photo', () => addTaskPhoto(task.id, photo, place));
    }
  };

  const complete = async () => {
    if (!task) return;
    if (remarks.trim().length < 3) {
      setRemarksError('Describe the repair that was done.');
      return;
    }
    if (repairPhotos.length < 1) {
      setActionError('Add at least one photo of the finished repair.');
      return;
    }
    if (await confirm('Mark as complete?', 'The task is closed once completed and cannot be reopened.', 'Mark complete')) {
      await act('complete', () => changeTaskStatus(task.id, 'completed', { repair_remarks: remarks.trim() }));
    }
  };

  const choose = async (officer: Officer) => {
    if (!task) return;
    setOfficerOpen(false);
    await act('assign', () => updateTask(task.id, { assigned_to: officer.id }));
  };

  const overdue = task ? isOverdue(task) : false;

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="Task" subtitle={task?.reference_code} onBack={() => navigation.goBack()} />
      {!task && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
      {error && (
        <View style={styles.gap}>
          <FormMessage tone="error" message={error} />
          <Button label="Try again" variant="secondary" onPress={load} />
        </View>
      )}

      {task && (
        <>
          <View style={styles.summary}>
            <StatusLabel kind="task" status={task.status} />
            <AppText variant="label" color={task.priority === 'urgent' ? 'error' : 'textSecondary'}>
              {PRIORITY_LABEL[task.priority]} priority
            </AppText>
          </View>

          {actionError && (
            <View style={styles.gap}>
              <FormMessage tone="error" message={actionError} />
            </View>
          )}

          {/* Officer: start */}
          {can('start') && (
            <View style={styles.gap}>
              <Button label="Start work" icon="play" fullWidth onPress={start} loading={busy === 'start'} />
            </View>
          )}

          {/* Engineer: assign, edit, cancel */}
          {(can('assign') || can('reassign')) && (
            <View style={styles.gap}>
              <Button
                label={can('assign') ? 'Assign an officer' : 'Reassign officer'}
                variant={can('assign') ? 'primary' : 'secondary'}
                icon="account-arrow-right-outline"
                fullWidth
                onPress={() => setOfficerOpen(true)}
                loading={busy === 'assign'}
              />
            </View>
          )}

          <SectionHeader label="Work" />
          <Fact label="Instructions">
            <AppText>{task.instructions || 'None given.'}</AppText>
          </Fact>
          <Fact label="Due">
            <AppText color={overdue ? 'error' : 'textPrimary'}>
              {task.due_date ? formatDay(task.due_date) : 'No due date'}
              {overdue ? ' (overdue)' : ''}
            </AppText>
          </Fact>
          <Fact label="Officer">
            <AppText>{task.officer ? task.officer.full_name : 'Not assigned yet'}</AppText>
          </Fact>

          <SectionHeader label="Inspection" />
          <ListRow
            title={task.inspection.reference_code}
            mono
            meta={`${CATEGORY_LABEL[task.inspection.category]}${task.inspection.address ? ` · ${task.inspection.address}` : ''}${
              task.inspection.ward_no !== null ? ` · Ward ${task.inspection.ward_no}` : ''
            }`}
            onPress={() => navigation.navigate('InspectionDetail', { id: task.inspection.id })}
          />

          {/* Repair: photos and completion */}
          {(task.status === 'in_progress' || task.status === 'completed' || repairPhotos.length > 0) && (
            <>
              <SectionHeader label="Repair" />
              {repairPhotos.length > 0 ? (
                <View style={styles.photos}>
                  {repairPhotos.map((image) => (
                    <View key={image.id} style={styles.photo}>
                      <AuthImage path={image.url} style={StyleSheet.absoluteFill} accessibilityLabel="Repair photo" />
                    </View>
                  ))}
                </View>
              ) : (
                <View style={styles.gap}>
                  <AppText color="textSecondary">No repair photos yet.</AppText>
                </View>
              )}
              {task.repair_remarks ? (
                <Fact label="Repair remarks">
                  <AppText>{task.repair_remarks}</AppText>
                </Fact>
              ) : null}
              {can('add_photo') && (
                <View style={styles.gap}>
                  <AppText variant="meta" color="textSecondary">
                    {repairPhotos.length} of {MAX_PHOTOS} photos. Add at least one of the finished repair.
                  </AppText>
                  <View style={styles.row}>
                    <Button
                      label="Take photo"
                      variant="secondary"
                      icon="camera-outline"
                      disabled={repairPhotos.length >= MAX_PHOTOS || busy !== null}
                      loading={busy === 'photo'}
                      onPress={() => addPhoto(takePhoto)}
                    />
                    <Button
                      label="Gallery"
                      variant="secondary"
                      icon="image-outline"
                      disabled={repairPhotos.length >= MAX_PHOTOS || busy !== null}
                      onPress={() => addPhoto(choosePhoto)}
                    />
                  </View>
                </View>
              )}
              {task.verification ? (
                <View style={styles.gap}>
                  <AppText variant="label">
                    Repair check:{' '}
                    {task.verification.outcome === 'verified'
                      ? 'verified'
                      : task.verification.outcome === 'flagged'
                        ? 'flagged'
                        : 'needs the engineer to look at the photos'}
                  </AppText>
                  {task.verification.checks.map((check) => (
                    <View key={check.key}>
                      <AppText color={check.status === 'failed' ? 'error' : 'textPrimary'}>
                        {check.label}:{' '}
                        {{ passed: 'passed', failed: 'failed', unknown: 'could not be told', not_available: 'not available yet' }[check.status]}
                      </AppText>
                      <AppText variant="meta" color="textSecondary">{check.detail}</AppText>
                    </View>
                  ))}
                  <AppText variant="meta" color="textSecondary">
                    The checks help the engineer; they never close or cancel a task by themselves.
                  </AppText>
                  {can('verify') ? (
                    <Button
                      label="Check again"
                      variant="secondary"
                      loading={busy === 'verify'}
                      onPress={() => act('verify', () => verifyTask(task.id))}
                    />
                  ) : null}
                </View>
              ) : null}
              {can('complete') && (
                <View style={styles.gap}>
                  <TextField
                    label="What was repaired"
                    value={remarks}
                    onChangeText={(text) => {
                      setRemarks(text);
                      setRemarksError(null);
                    }}
                    multiline
                    maxLength={2000}
                    error={remarksError}
                  />
                  <Button label="Mark complete" icon="check" fullWidth onPress={complete} loading={busy === 'complete'} />
                </View>
              )}
            </>
          )}

          {(can('edit') || can('cancel')) && (
            <>
              <SectionHeader label="Manage" />
              <View style={styles.gap}>
                {can('edit') && (
                  <Button
                    label="Edit details"
                    variant="secondary"
                    icon="pencil-outline"
                    onPress={() => navigation.navigate('TaskForm', { taskId: task.id })}
                  />
                )}
                {can('cancel') && <Button label="Cancel task" variant="quiet" icon="close-circle-outline" onPress={() => setCancelOpen(true)} />}
              </View>
            </>
          )}

          <SectionHeader label="Progress" />
          {[...task.history].reverse().map((entry, index) => (
            <View key={index} style={styles.fact}>
              <AppText>{STATUS_WORD[entry.to_status] ?? entry.to_status}</AppText>
              {entry.note ? <AppText color="textSecondary">{entry.note}</AppText> : null}
              <AppText variant="meta" color="textSecondary">
                {entry.user.full_name}, {formatDateTime(entry.created_at)}
              </AppText>
            </View>
          ))}

          <SectionHeader label="Details" />
          <Fact label="Requested by">
            <AppText>
              {task.creator.full_name}, {formatDateTime(task.created_at)}
            </AppText>
          </Fact>
          {task.approver && task.approved_at ? (
            <Fact label="Approved by">
              <AppText>
                {task.approver.full_name}, {formatDateTime(task.approved_at)}
              </AppText>
            </Fact>
          ) : null}
          {task.completed_at ? (
            <Fact label="Completed">
              <AppText>{formatDateTime(task.completed_at)}</AppText>
            </Fact>
          ) : null}
        </>
      )}

      <OfficerSheet visible={officerOpen} currentId={task?.officer?.id} onClose={() => setOfficerOpen(false)} onChoose={choose} />
      <TextSheet
        visible={cancelOpen}
        title="Cancel this task?"
        message="A cancelled task cannot be reopened. Create a new request if the work is still needed."
        label="Reason for cancelling"
        confirmLabel="Cancel task"
        onClose={() => setCancelOpen(false)}
        onSubmit={async (note) => {
          if (!task) return null;
          try {
            setTask(await changeTaskStatus(task.id, 'cancelled', { note }));
            setCancelOpen(false);
            return null;
          } catch (failure) {
            return parseApiError(failure).message;
          }
        }}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  gap: { gap: spacing.md, paddingTop: spacing.md },
  wait: { marginTop: spacing.xl },
  summary: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingVertical: spacing.md },
  row: { flexDirection: 'row', gap: spacing.sm },
  fact: {
    gap: 2,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  photos: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, paddingTop: spacing.md },
  photo: { width: 96, height: 96, backgroundColor: colors.border, overflow: 'hidden' },
});
