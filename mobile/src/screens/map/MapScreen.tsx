import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useMemo, useRef, useState } from 'react';
import { Linking, Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { parseApiError } from '../../api/errors';
import { getLocations, type LocationFilters } from '../../api/locations';
import type { MapLocation } from '../../api/types';
import { AppText, Button, FormMessage, Icon, ScreenHeader, SeverityIndicator, StatusLabel, TabStrip } from '../../components';
import { CATEGORY_LABEL } from '../../inspections/labels';
import { readCurrentFix } from '../../location/useCurrentLocation';
import { LeafletMapView } from '../../map/LeafletMapView';
import { toMarker } from '../../map/markers';
import type { Bounds, MapView } from '../../map/protocol';
import type { RootStackParamList } from '../../navigation/types';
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

/** Every inspection as a marker on OpenStreetMap, coloured by severity. */
export function MapScreen() {
  const navigation = useNavigation<Nav>();
  const [status, setStatus] = useState<StatusFilter>('all');
  const [severity, setSeverity] = useState<SeverityFilter>('any');
  const [locations, setLocations] = useState<MapLocation[]>([]);
  const [meta, setMeta] = useState({ returned: 0, total: 0, truncated: false });
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [fitKey, setFitKey] = useState(0);
  const [view, setView] = useState<MapView | undefined>(undefined);
  const [me, setMe] = useState<{ lat: number; lng: number } | null>(null);
  const [locating, setLocating] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const ticket = useRef(0);
  const byBox = useRef(false); // true once the list is limited to the visible area

  const filters = useMemo((): LocationFilters => {
    const f: LocationFilters = {};
    if (status !== 'all') f.status = status;
    if (severity !== 'any') f.severity = severity;
    return f;
  }, [status, severity]);

  /** Loads everything for the filters; zooms to fit only when asked to. */
  const loadAll = useCallback(
    async (fit: boolean) => {
      const mine = ++ticket.current;
      try {
        const result = await getLocations(filters);
        if (mine !== ticket.current) return;
        byBox.current = false;
        setLocations(result.items);
        setMeta(result.meta);
        setError(null);
        if (fit) setFitKey((n) => n + 1);
      } catch (failure) {
        if (mine === ticket.current) setError(parseApiError(failure).message);
      } finally {
        if (mine === ticket.current) setLoaded(true);
      }
    },
    [filters],
  );

  // A new filter zooms to the new result. Coming back to the tab only refreshes it.
  const lastFilters = useRef<LocationFilters | null>(null);
  useFocusEffect(
    useCallback(() => {
      const changed = lastFilters.current !== filters;
      lastFilters.current = filters;
      void loadAll(changed);
    }, [filters, loadAll]),
  );

  // Too many markers for one answer: once the person moves the map, load just what is in view.
  const onMoved = useCallback(
    async ({ bounds, user }: { bounds: Bounds; zoom: number; user: boolean }) => {
      if (!user || !(meta.truncated || byBox.current)) return;
      const mine = ++ticket.current;
      try {
        const result = await getLocations(filters, bounds);
        if (mine !== ticket.current) return;
        byBox.current = true;
        setLocations(result.items);
        setMeta(result.meta);
      } catch {
        /* keep what is already shown */
      }
    },
    [filters, meta.truncated],
  );

  const markers = useMemo(() => locations.map(toMarker), [locations]);
  const selected = locations.find((l) => l.id === selectedId) ?? null;

  const showMe = async () => {
    setLocating(true);
    setNotice(null);
    const fix = await readCurrentFix();
    setLocating(false);
    if (!fix) {
      setNotice('Could not read your location. Check that location is on and allowed for this app.');
      return;
    }
    setMe({ lat: fix.latitude, lng: fix.longitude });
    setView({ lat: fix.latitude, lng: fix.longitude, zoom: 16, key: Date.now() });
  };

  const directions = (l: MapLocation) =>
    Linking.openURL(`https://www.google.com/maps/dir/?api=1&destination=${l.latitude},${l.longitude}`);

  const subtitle = !loaded
    ? undefined
    : meta.truncated
      ? `Showing ${meta.returned} of ${meta.total}. Zoom in to see the rest.`
      : `${meta.total} ${meta.total === 1 ? 'inspection' : 'inspections'}`;

  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <View style={styles.top}>
        <ScreenHeader title="Map" subtitle={subtitle} />
        <TabStrip label="Status" options={STATUS_OPTIONS} value={status} onChange={setStatus} />
        <TabStrip label="Severity" options={SEVERITY_OPTIONS} value={severity} onChange={setSeverity} />
      </View>

      <View style={styles.mapArea}>
        <LeafletMapView
          mode="markers"
          markers={markers}
          fitKey={fitKey}
          selectedId={selectedId}
          view={view}
          me={me}
          onSelect={setSelectedId}
          onDeselect={() => setSelectedId(null)}
          onMoved={onMoved}
        />

        {loaded && !error && locations.length === 0 && (
          <View style={styles.floating} pointerEvents="none">
            <AppText>No inspections match these filters.</AppText>
          </View>
        )}
        {(error || notice) && (
          <View style={styles.floating}>
            <FormMessage tone="error" message={error ?? notice ?? ''} />
            {error && <Button label="Try again" variant="secondary" onPress={() => loadAll(true)} />}
          </View>
        )}

        <Pressable
          onPress={showMe}
          disabled={locating}
          accessibilityRole="button"
          accessibilityLabel="Show my location"
          style={[styles.locate, selected ? styles.locateRaised : null]}
        >
          <Icon name={locating ? 'progress-clock' : 'crosshairs-gps'} size={24} color="primary" />
        </Pressable>

        {selected && (
          <View style={styles.sheet}>
            <View style={styles.sheetTop}>
              <AppText variant="code">{selected.reference_code}</AppText>
              <Pressable onPress={() => setSelectedId(null)} accessibilityRole="button" accessibilityLabel="Close" hitSlop={12}>
                <Icon name="close" size={22} color="secondary" />
              </Pressable>
            </View>
            <View style={styles.sheetRow}>
              <StatusLabel kind="inspection" status={selected.status} />
              <SeverityIndicator severity={selected.overall_severity} />
            </View>
            <AppText variant="meta" color="textSecondary" numberOfLines={2}>
              {CATEGORY_LABEL[selected.category]}
              {selected.address ? ` · ${selected.address}` : ''}
              {selected.ward_no !== null ? ` · Ward ${selected.ward_no}` : ''}
              {selected.task ? ` · Task ${selected.task.reference_code}` : ''}
            </AppText>
            <View style={styles.sheetActions}>
              <View style={styles.grow}>
                <Button
                  label="Open details"
                  fullWidth
                  onPress={() => navigation.navigate('InspectionDetail', { id: selected.id })}
                />
              </View>
              <Button label="Directions" variant="secondary" icon="directions" onPress={() => directions(selected)} />
            </View>
          </View>
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.background },
  top: { paddingHorizontal: spacing.lg, backgroundColor: colors.background },
  mapArea: { flex: 1, borderTopWidth: 1, borderTopColor: colors.border },
  floating: {
    position: 'absolute',
    top: spacing.md,
    left: spacing.lg,
    right: spacing.lg,
    gap: spacing.sm,
    padding: spacing.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  locate: {
    position: 'absolute',
    right: spacing.lg,
    bottom: spacing.lg,
    width: 48,
    height: 48,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  locateRaised: { bottom: 190 },
  sheet: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    gap: spacing.sm,
    padding: spacing.lg,
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderTopColor: colors.primary,
  },
  sheetTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  sheetRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  sheetActions: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, marginTop: spacing.xs },
  grow: { flex: 1 },
});
