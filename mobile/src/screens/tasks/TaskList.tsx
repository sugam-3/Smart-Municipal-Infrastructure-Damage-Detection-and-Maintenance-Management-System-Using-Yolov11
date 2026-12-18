import { useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useMemo, useState, type ReactNode } from 'react';
import { ActivityIndicator, FlatList, RefreshControl, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { listTasks } from '../../api/tasks';
import type { TaskStatus } from '../../api/types';
import { AppText, Button, EmptyState, FormMessage, ScreenHeader, TabStrip, TaskRow } from '../../components';
import { usePagedList } from '../../hooks/usePagedList';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList>;
export type TaskOption = { value: string; label: string; status?: TaskStatus };

type Props = {
  title: string;
  subtitle?: string;
  /** Filter choices. One option with no strip shown when there is only one. */
  options: TaskOption[];
  showOfficer: boolean;
  emptyMessage: (option: TaskOption) => string;
  /** Shown between the title and the filter strip, such as a few figures. */
  header?: ReactNode;
  /** Leaves out the title and the top edge, for use inside another screen. */
  embedded?: boolean;
};

/** A paged list of maintenance tasks with a status filter. Used by the engineer and the officer. */
export function TaskList({ title, subtitle, options, showOfficer, emptyMessage, header, embedded = false }: Props) {
  const navigation = useNavigation<Nav>();
  const [choice, setChoice] = useState(options[0].value);
  const option = options.find((o) => o.value === choice) ?? options[0];
  const filters = useMemo(() => ({ status: option.status }), [option.status]);
  const list = usePagedList(filters, listTasks);

  const top = (
    <View>
      {embedded ? (
        <AppText variant="meta" color="textSecondary" style={styles.count}>
          {list.firstLoad ? ' ' : `${list.total} ${list.total === 1 ? 'task' : 'tasks'}`}
        </AppText>
      ) : (
      <ScreenHeader title={title} subtitle={list.firstLoad ? subtitle : (subtitle ? `${subtitle} · ` : '') + `${list.total} ${list.total === 1 ? 'task' : 'tasks'}`} />
      )}
      {header}
      {options.length > 1 && (
        <View style={styles.strip}>
          <TabStrip label="Status" options={options} value={option.value} onChange={setChoice} />
        </View>
      )}
      {list.error && (
        <View style={styles.message}>
          <FormMessage tone="error" message={list.error} />
          <Button label="Try again" variant="secondary" onPress={list.reload} />
        </View>
      )}
    </View>
  );

  return (
    <SafeAreaView style={styles.root} edges={embedded ? [] : ['top']}>
      <FlatList
        data={list.items}
        keyExtractor={(task) => String(task.id)}
        renderItem={({ item }) => (
          <TaskRow task={item} showOfficer={showOfficer} onPress={() => navigation.navigate('TaskDetail', { id: item.id })} />
        )}
        ListHeaderComponent={top}
        ListEmptyComponent={
          list.firstLoad ? (
            <ActivityIndicator color={colors.primary} style={styles.wait} />
          ) : list.error ? (
            <View />
          ) : (
            <EmptyState icon="wrench-outline" title="No tasks here" message={emptyMessage(option)} />
          )
        }
        ListFooterComponent={list.loadingMore ? <ActivityIndicator color={colors.primary} style={styles.wait} /> : <View />}
        onEndReached={list.loadMore}
        onEndReachedThreshold={0.4}
        refreshControl={<RefreshControl refreshing={list.refreshing} onRefresh={list.refresh} />}
        contentContainerStyle={styles.content}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.background },
  content: { paddingHorizontal: spacing.lg, paddingBottom: spacing.xl },
  count: { paddingVertical: spacing.sm },
  strip: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  message: { gap: spacing.md, paddingVertical: spacing.md },
  wait: { marginTop: spacing.xl },
});
