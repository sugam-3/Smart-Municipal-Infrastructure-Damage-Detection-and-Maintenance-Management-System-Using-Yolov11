import { useEffect, useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { changeSeverity } from '../../../api/inspections';
import { parseApiError } from '../../../api/errors';
import type { Detection } from '../../../api/types';
import { AppText, Button, FormMessage, SeverityIndicator, TextField } from '../../../components';
import { colors, SEVERITIES, spacing, TOUCH } from '../../../theme';

type Props = {
  detection: Detection | null;
  number: number;
  onClose: () => void;
  /** Called after the server accepted the change. */
  onSaved: () => void;
};

/** Lets the engineer change one detection's severity. A reason is always required. */
export function SeveritySheet({ detection, number, onClose, onSaved }: Props) {
  const [severity, setSeverity] = useState<string | null>(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldError, setFieldError] = useState<string | null>(null);

  useEffect(() => {
    setSeverity(detection?.severity ?? null);
    setReason('');
    setError(null);
    setFieldError(null);
  }, [detection]);

  const save = async () => {
    if (!detection || !severity) return;
    if (severity === detection.severity) {
      setError('Choose a different severity from the current one.');
      return;
    }
    const trimmed = reason.trim();
    if (trimmed.length < 3) {
      setFieldError('Give a reason of at least 3 characters.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await changeSeverity(detection.id, severity, trimmed);
      onSaved();
    } catch (failure) {
      const parsed = parseApiError(failure);
      setError(parsed.fields?.reason?.[0] ?? parsed.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal visible={detection !== null} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <Pressable style={StyleSheet.absoluteFill} onPress={onClose} accessibilityLabel="Close" />
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
          <View style={styles.sheet}>
            <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.content}>
              <AppText variant="heading">
                Detection {number}: {detection?.class_name}
              </AppText>
              <AppText variant="meta" color="textSecondary">
                The rules gave {detection?.system_severity}. Your change is recorded with your reason.
              </AppText>
              <View accessibilityRole="radiogroup">
                {SEVERITIES.map((level) => {
                  const selected = level === severity;
                  return (
                    <Pressable
                      key={level}
                      onPress={() => {
                        setSeverity(level);
                        setError(null);
                      }}
                      accessibilityRole="radio"
                      accessibilityState={{ selected }}
                      accessibilityLabel={level}
                      style={[styles.option, selected && styles.optionSelected]}
                    >
                      <SeverityIndicator severity={level} />
                    </Pressable>
                  );
                })}
              </View>
              <TextField
                label="Reason for the change"
                value={reason}
                onChangeText={(text) => {
                  setReason(text);
                  setFieldError(null);
                }}
                multiline
                maxLength={500}
                error={fieldError}
              />
              {error && <FormMessage tone="error" message={error} />}
              <Button label="Save severity" onPress={save} loading={busy} fullWidth />
              <Button label="Cancel" variant="quiet" onPress={onClose} disabled={busy} />
            </ScrollView>
          </View>
        </KeyboardAvoidingView>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: colors.scrim, justifyContent: 'flex-end' },
  sheet: { backgroundColor: colors.surface, maxHeight: '90%' },
  content: { padding: spacing.lg, gap: spacing.md },
  option: {
    minHeight: TOUCH,
    justifyContent: 'center',
    paddingHorizontal: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
    borderLeftWidth: 4,
    borderLeftColor: 'transparent',
  },
  optionSelected: { borderLeftColor: colors.primary, backgroundColor: colors.background },
});
