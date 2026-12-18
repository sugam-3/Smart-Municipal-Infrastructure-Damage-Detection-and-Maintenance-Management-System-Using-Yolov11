import { useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { ActivityIndicator, FlatList, RefreshControl, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { listReports } from '../../api/reports';
import { AppText, Button, EmptyState, FormMessage, ReportRow, ScreenHeader } from '../../components';
import { usePagedList } from '../../hooks/usePagedList';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList>;
const NO_FILTERS = {};

type Props = {
  /** Show a title and a back button, as a screen of its own. Otherwise it sits inside another screen. */
  standalone?: boolean;
};

/** The newest report of every inspection. A report is saved when detection finishes and again after review. */
export function ReportsList({ standalone = false }: Props) {
  const navigation = useNavigation<Nav>();
  const list = usePagedList(NO_FILTERS, listReports);
  const count = list.firstLoad ? undefined : `${list.total} ${list.total === 1 ? 'report' : 'reports'}`;
  return (
    <SafeAreaView style={styles.root} edges={standalone ? ['top', 'bottom'] : []}>
      <FlatList
        data={list.items}
        keyExtractor={(report) => String(report.id)}
        renderItem={({ item }) => (
          <ReportRow report={item} onPress={() => navigation.navigate('ReportDetail', { id: item.id })} />
        )}
        ListHeaderComponent={
          <View>
            {standalone ? (
              <ScreenHeader title="Reports" subtitle={count} onBack={() => navigation.goBack()} />
            ) : (
              <AppText variant="meta" color="textSecondary" style={styles.count}>
                {count ?? ' '}
              </AppText>
            )}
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
            <EmptyState
              icon="file-document-outline"
              title="No reports yet"
              message="A report is saved when damage detection finishes, and again after the inspection is reviewed."
            />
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
  message: { gap: spacing.md, paddingVertical: spacing.md },
  wait: { marginTop: spacing.xl },
});
