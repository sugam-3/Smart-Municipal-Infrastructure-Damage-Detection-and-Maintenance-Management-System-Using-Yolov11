import { useEffect, useState } from 'react';
import { ActivityIndicator, Modal, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { parseApiError } from '../../../api/errors';
import { listOfficers } from '../../../api/tasks';
import type { Officer } from '../../../api/types';
import { AppText, Button, FormMessage } from '../../../components';
import { colors, spacing, TOUCH } from '../../../theme';

type Props = {
  visible: boolean;
  /** The officer already chosen, marked in the list. */
  currentId?: number | null;
  onClose: () => void;
  onChoose: (officer: Officer) => void;
};

/** Pick a maintenance officer. Each shows how many open tasks they already have. */
export function OfficerSheet({ visible, currentId, onClose, onChoose }: Props) {
  const [officers, setOfficers] = useState<Officer[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!visible) return;
    setOfficers(null);
    setError(null);
    listOfficers().then(setOfficers, (failure) => setError(parseApiError(failure).message));
  }, [visible]);

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <Pressable style={StyleSheet.absoluteFill} onPress={onClose} accessibilityLabel="Close" />
        <View style={styles.sheet}>
          <ScrollView contentContainerStyle={styles.content}>
            <AppText variant="heading">Choose an officer</AppText>
            {!officers && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
            {error && <FormMessage tone="error" message={error} />}
            {officers && officers.length === 0 && (
              <AppText color="textSecondary">There are no active maintenance officers. An administrator can approve one.</AppText>
            )}
            {officers?.map((officer) => {
              const selected = officer.id === currentId;
              return (
                <Pressable
                  key={officer.id}
                  onPress={() => onChoose(officer)}
                  accessibilityRole="button"
                  accessibilityLabel={`${officer.full_name}, ${officer.open_tasks} open tasks`}
                  accessibilityState={{ selected }}
                  style={[styles.option, selected && styles.selected]}
                >
                  <AppText>{officer.full_name}</AppText>
                  <AppText variant="meta" color="textSecondary">
                    {officer.open_tasks} open {officer.open_tasks === 1 ? 'task' : 'tasks'}
                    {officer.phone ? ` · ${officer.phone}` : ''}
                  </AppText>
                </Pressable>
              );
            })}
            <Button label="Cancel" variant="quiet" onPress={onClose} />
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: colors.scrim, justifyContent: 'flex-end' },
  sheet: { backgroundColor: colors.surface, maxHeight: '80%' },
  content: { padding: spacing.lg, gap: spacing.sm },
  wait: { marginVertical: spacing.lg },
  option: {
    minHeight: TOUCH,
    justifyContent: 'center',
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
    borderLeftWidth: 4,
    borderLeftColor: 'transparent',
  },
  selected: { borderLeftColor: colors.primary, backgroundColor: colors.background },
});
