import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { parseApiError } from '../../api/errors';
import { getInspection } from '../../api/inspections';
import { createTask, getTask, updateTask, type TaskInput } from '../../api/tasks';
import type { Officer, TaskPriority } from '../../api/types';
import { AppText, Button, FormMessage, Screen, ScreenHeader, SegmentedControl, TextField } from '../../components';
import { PRIORITY_FOR_SEVERITY, PRIORITY_OPTIONS } from '../../inspections/labels';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';
import { today } from '../../utils/format';
import { OfficerSheet } from './parts/OfficerSheet';

type Nav = NativeStackNavigationProp<RootStackParamList, 'TaskForm'>;

/** Accepts YYYY-MM-DD for a real day that is not already in the past. Empty is allowed. */
function checkDay(text: string): string | null {
  const day = text.trim();
  if (day === '') return null;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return 'Write the date as YYYY-MM-DD, for example 2026-12-31.';
  const [y, m, d] = day.split('-').map(Number);
  const real = new Date(y, m - 1, d);
  if (real.getFullYear() !== y || real.getMonth() !== m - 1 || real.getDate() !== d) return 'That date does not exist.';
  if (day < today()) return 'The due date is in the past.';
  return null;
}

/** Create a maintenance request for a reviewed inspection, or edit an open task. */
export function TaskFormScreen() {
  const navigation = useNavigation<Nav>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'TaskForm'>>();
  const editingId = 'taskId' in params ? params.taskId : null;
  const inspectionId = 'inspectionId' in params ? params.inspectionId : null;

  const [code, setCode] = useState<string | undefined>();
  const [loading, setLoading] = useState(true);
  const [priority, setPriority] = useState<TaskPriority>('normal');
  const [due, setDue] = useState('');
  const [dueError, setDueError] = useState<string | null>(null);
  const [instructions, setInstructions] = useState('');
  const [officer, setOfficer] = useState<Officer | null>(null);
  const [officerOpen, setOfficerOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        if (editingId !== null) {
          const task = await getTask(editingId);
          setCode(task.reference_code);
          setPriority(task.priority);
          setDue(task.due_date ?? '');
          setInstructions(task.instructions ?? '');
        } else if (inspectionId !== null) {
          const inspection = await getInspection(inspectionId);
          setCode(inspection.reference_code);
          if (inspection.overall_severity) setPriority(PRIORITY_FOR_SEVERITY[inspection.overall_severity]);
        }
      } catch (failure) {
        setError(parseApiError(failure).message);
      } finally {
        setLoading(false);
      }
    })();
  }, [editingId, inspectionId]);

  const save = async () => {
    const problem = checkDay(due);
    setDueError(problem);
    if (problem) return;
    setBusy(true);
    setError(null);
    const input: TaskInput = {
      priority,
      due_date: due.trim() === '' ? null : due.trim(),
      instructions: instructions.trim() === '' ? null : instructions.trim(),
    };
    try {
      if (editingId !== null) {
        await updateTask(editingId, input);
        navigation.goBack();
      } else if (inspectionId !== null) {
        if (officer) input.assigned_to = officer.id;
        const task = await createTask(inspectionId, input);
        navigation.replace('TaskDetail', { id: task.id });
      }
    } catch (failure) {
      const parsed = parseApiError(failure);
      const fieldMessage = parsed.fields?.due_date?.[0];
      if (fieldMessage) setDueError(fieldMessage);
      else setError(parsed.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title={editingId !== null ? 'Edit task' : 'Request maintenance'} subtitle={code} onBack={() => navigation.goBack()} />
      {loading ? (
        <ActivityIndicator color={colors.primary} style={styles.wait} />
      ) : (
        <View style={styles.form}>
          <SegmentedControl<TaskPriority> label="Priority" options={PRIORITY_OPTIONS} value={priority} onChange={setPriority} />
          <TextField
            label="Due date (optional)"
            value={due}
            onChangeText={(text) => {
              setDue(text);
              setDueError(null);
            }}
            hint="YYYY-MM-DD"
            keyboardType="numbers-and-punctuation"
            autoCapitalize="none"
            autoCorrect={false}
            maxLength={10}
            error={dueError}
          />
          <TextField label="Instructions for the officer (optional)" value={instructions} onChangeText={setInstructions} multiline maxLength={2000} />

          {editingId === null && (
            <View style={styles.officer}>
              <AppText variant="label">Officer</AppText>
              <AppText color={officer ? 'textPrimary' : 'textSecondary'}>
                {officer ? `${officer.full_name} (${officer.open_tasks} open)` : 'Not assigned yet. You can assign one later.'}
              </AppText>
              <View style={styles.row}>
                <Button label={officer ? 'Change officer' : 'Choose officer'} variant="secondary" icon="account-outline" onPress={() => setOfficerOpen(true)} />
                {officer && <Button label="Remove" variant="quiet" onPress={() => setOfficer(null)} />}
              </View>
            </View>
          )}

          {error && <FormMessage tone="error" message={error} />}
          <Button label={editingId !== null ? 'Save changes' : 'Create request'} fullWidth onPress={save} loading={busy} />
        </View>
      )}
      <OfficerSheet
        visible={officerOpen}
        currentId={officer?.id}
        onClose={() => setOfficerOpen(false)}
        onChoose={(chosen) => {
          setOfficer(chosen);
          setOfficerOpen(false);
        }}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  wait: { marginTop: spacing.xl },
  form: { gap: spacing.lg, paddingTop: spacing.md },
  officer: { gap: spacing.xs },
  row: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.xs },
});
