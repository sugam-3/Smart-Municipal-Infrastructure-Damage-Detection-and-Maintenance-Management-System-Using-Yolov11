import { useEffect, useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { colors, spacing } from '../theme';
import { AppText } from './AppText';
import { Button } from './Button';
import { FormMessage } from './FormMessage';
import { TextField } from './TextField';

type Props = {
  visible: boolean;
  title: string;
  message?: string;
  label: string;
  confirmLabel: string;
  /** Text shorter than this is refused before anything is sent. */
  minLength?: number;
  maxLength?: number;
  onClose: () => void;
  /** Returns an error message to show, or null when it worked (the sheet then closes). */
  onSubmit: (text: string) => Promise<string | null>;
};

/** A bottom sheet that asks for one piece of text, such as the reason for cancelling. */
export function TextSheet({ visible, title, message, label, confirmLabel, minLength = 3, maxLength = 500, onClose, onSubmit }: Props) {
  const [text, setText] = useState('');
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (visible) {
      setText('');
      setFieldError(null);
      setError(null);
    }
  }, [visible]);

  const submit = async () => {
    const trimmed = text.trim();
    if (trimmed.length < minLength) {
      setFieldError(`Write at least ${minLength} characters.`);
      return;
    }
    setBusy(true);
    setError(null);
    const problem = await onSubmit(trimmed);
    setBusy(false);
    if (problem) setError(problem);
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <Pressable style={StyleSheet.absoluteFill} onPress={onClose} accessibilityLabel="Close" />
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
          <View style={styles.sheet}>
            <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.content}>
              <AppText variant="heading">{title}</AppText>
              {message ? (
                <AppText variant="meta" color="textSecondary">
                  {message}
                </AppText>
              ) : null}
              <TextField
                label={label}
                value={text}
                onChangeText={(value) => {
                  setText(value);
                  setFieldError(null);
                }}
                multiline
                maxLength={maxLength}
                error={fieldError}
              />
              {error && <FormMessage tone="error" message={error} />}
              <Button label={confirmLabel} onPress={submit} loading={busy} fullWidth />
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
});
