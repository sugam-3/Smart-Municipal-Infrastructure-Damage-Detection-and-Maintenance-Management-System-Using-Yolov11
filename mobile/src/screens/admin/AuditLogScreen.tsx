import { useNavigation } from '@react-navigation/native';
import { ActivityIndicator, FlatList, RefreshControl, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { listAuditLogs } from '../../api/admin';
import { Button, EmptyState, FormMessage, ListRow, ScreenHeader } from '../../components';
import { usePagedList } from '../../hooks/usePagedList';
import { describeAction } from '../../inspections/labels';
import { colors, spacing } from '../../theme';
import { formatDateTime } from '../../utils/format';

const NO_FILTERS = {};

/** Every recorded action, newest first. */
export function AuditLogScreen() {
  const navigation = useNavigation();
  const list = usePagedList(NO_FILTERS, listAuditLogs);
  return (
    <SafeAreaView style={styles.root} edges={['top', 'bottom']}>
      <FlatList
        data={list.items}
        keyExtractor={(entry) => String(entry.id)}
        renderItem={({ item }) => (
          <ListRow
            title={describeAction(item.action)}
            meta={`${item.actor?.full_name ?? 'System'}, ${formatDateTime(item.created_at)}${
              item.entity_id !== null ? ` · ${item.entity_type} ${item.entity_id}` : ''
            }`}
          />
        )}
        ListHeaderComponent={
          <View>
            <ScreenHeader title="Activity" subtitle={list.firstLoad ? undefined : `${list.total} entries`} onBack={() => navigation.goBack()} />
            {list.error && (
              <View style={styles.message}>
                <FormMessage tone="error" message={list.error} />
                <Button label="Try again" variant="secondary" onPress={list.reload} />
              </View>
            )}
          </View>
        }
        ListEmptyComponent={
          list.firstLoad ? (
            <ActivityIndicator color={colors.primary} style={styles.wait} />
          ) : list.error ? (
            <View />
          ) : (
            <EmptyState icon="history" title="No activity yet" message="Actions in the system are recorded here." />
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
  message: { gap: spacing.md, paddingVertical: spacing.md },
  wait: { marginTop: spacing.xl },
});
