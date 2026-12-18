import { useFocusEffect, useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, RefreshControl, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { parseApiError } from '../../api/errors';
import { listInspections, type InspectionFilters } from '../../api/inspections';
import type { InspectionSummary } from '../../api/types';
import {
  AppText,
  Button,
  EmptyState,
  FormMessage,
  Icon,
  InspectionRow,
  ScreenHeader,
  TabStrip,
  TextField,
} from '../../components';
import type { EngineerTabParamList, RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList>;
type StatusFilter = 'all' | 'completed' | 'reviewed' | 'failed';
type SeverityFilter = 'any' | 'Critical' | 'High' | 'Medium' | 'Low';

const STATUS_OPTIONS: { value: StatusFilter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'completed', label: 'Awaiting review' },
  { value: 'reviewed', label: 'Reviewed' },
  { value: 'failed', label: 'Detection failed' },
];
const SEVERITY_OPTIONS: { value: SeverityFilter; label: string }[] = [
  { value: 'any', label: 'Any severity' },
  { value: 'Critical', label: 'Critical' },
  { value: 'High', label: 'High' },
  { value: 'Medium', label: 'Medium' },
  { value: 'Low', label: 'Low' },
];

/** Every inspection, newest first, with search and filters. */
export function InspectionsListScreen() {
  return <InspectionsList />;
}

/** `embedded` leaves out the title and the top edge, for use inside another screen. */
export function InspectionsList({ embedded = false }: { embedded?: boolean }) {
  const navigation = useNavigation<Nav>();
  const route = useRoute<RouteProp<EngineerTabParamList, 'Inspections'>>();

  const [status, setStatus] = useState<StatusFilter>('all');
  const [severity, setSeverity] = useState<SeverityFilter>('any');
  const [mine, setMine] = useState(false);
  const [search, setSearch] = useState('');
  const [q, setQ] = useState('');

  const [items, setItems] = useState<InspectionSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [firstLoad, setFirstLoad] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);

  // Arriving from Home with a ready-made filter.
  const wanted = route.params?.status;
  useEffect(() => {
    if (wanted) setStatus(wanted);
  }, [wanted]);

  // Search waits until typing pauses.
  useEffect(() => {
    const timer = setTimeout(() => setQ(search.trim()), 400);
    return () => clearTimeout(timer);
  }, [search]);

  const filters = useCallback((): InspectionFilters => {
    const f: InspectionFilters = {};
    if (status !== 'all') f.status = status;
    if (severity !== 'any') f.severity = severity;
    if (mine) f.mine = true;
    if (q) f.q = q;
    return f;
  }, [status, severity, mine, q]);

  const loadFirst = useCallback(async () => {
    const ticket = ++latest.current;
    try {
      const result = await listInspections(filters(), 1);
      if (ticket !== latest.current) return; // a newer request replaced this one
      setItems(result.items);
      setTotal(result.meta.total);
      setPages(result.meta.pages);
      setPage(1);
      setError(null);
    } catch (failure) {
      if (ticket === latest.current) setError(parseApiError(failure).message);
    } finally {
      if (ticket === latest.current) {
        setFirstLoad(false);
        setRefreshing(false);
      }
    }
  }, [filters]);

  // Reload when a filter changes and whenever the tab comes back into view,
  // because an inspection may have been reviewed in the meantime.
  useFocusEffect(
    useCallback(() => {
      void loadFirst();
    }, [loadFirst]),
  );

  const loadMore = async () => {
    if (loadingMore || firstLoad || page >= pages) return;
    const ticket = latest.current;
    setLoadingMore(true);
    try {
      const result = await listInspections(filters(), page + 1);
      if (ticket !== latest.current) return;
      setItems((current) => [...current, ...result.items.filter((n) => !current.some((c) => c.id === n.id))]);
      setPage(page + 1);
      setPages(result.meta.pages);
    } catch (failure) {
      setError(parseApiError(failure).message);
    } finally {
      setLoadingMore(false);
    }
  };

  const filtered = status !== 'all' || severity !== 'any' || mine || q !== '';
  const clear = () => {
    setStatus('all');
    setSeverity('any');
    setMine(false);
    setSearch('');
    setQ('');
  };

  const header = (
    <View>
      {embedded ? (
        <AppText variant="meta" color="textSecondary" style={styles.count}>
          {firstLoad ? ' ' : `${total} ${total === 1 ? 'record' : 'records'}`}
        </AppText>
      ) : (
        <ScreenHeader title="Inspections" subtitle={firstLoad ? undefined : `${total} ${total === 1 ? 'record' : 'records'}`} />
      )}
      <TextField label="Search" value={search} onChangeText={setSearch} hint="Reference code or address" autoCorrect={false} autoCapitalize="none" />
      <View style={styles.strip}>
        <TabStrip label="Status" options={STATUS_OPTIONS} value={status} onChange={setStatus} />
      </View>
      <View style={styles.strip}>
        <TabStrip label="Severity" options={SEVERITY_OPTIONS} value={severity} onChange={setSeverity} />
      </View>
      <Pressable
        onPress={() => setMine((value) => !value)}
        accessibilityRole="checkbox"
        accessibilityState={{ checked: mine }}
        style={styles.mine}
      >
        <Icon name={mine ? 'checkbox-marked' : 'checkbox-blank-outline'} size={22} color={mine ? 'primary' : 'secondary'} />
        <AppText>Only my inspections</AppText>
      </Pressable>
      {error && (
        <View style={styles.message}>
          <FormMessage tone="error" message={error} />
          <Button label="Try again" variant="secondary" onPress={loadFirst} />
        </View>
      )}
    </View>
  );

  return (
    <SafeAreaView style={styles.root} edges={embedded ? [] : ['top']}>
      <FlatList
        data={items}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item }) => (
          <InspectionRow item={item} onPress={() => navigation.navigate('InspectionDetail', { id: item.id })} />
        )}
        ListHeaderComponent={header}
        ListEmptyComponent={
          firstLoad ? (
            <ActivityIndicator color={colors.primary} style={styles.wait} />
          ) : error ? <View /> : filtered ? (
            <EmptyState
              icon="filter-off-outline"
              title="Nothing matches"
              message="No inspection fits these filters."
              actionLabel="Clear filters"
              onAction={clear}
            />
          ) : (
            <EmptyState
              icon="clipboard-text-outline"
              title="No inspections yet"
              message="Inspections appear here once an engineer submits one."
              actionLabel="New inspection"
              onAction={() => navigation.navigate('NewInspection')}
            />
          )
        }
        ListFooterComponent={loadingMore ? <ActivityIndicator color={colors.primary} style={styles.wait} /> : <View />}
        onEndReached={loadMore}
        onEndReachedThreshold={0.4}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              void loadFirst();
            }}
          />
        }
        keyboardShouldPersistTaps="handled"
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
  mine: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 48 },
  message: { gap: spacing.md, paddingVertical: spacing.md },
  wait: { marginTop: spacing.xl },
});
