import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useEffect, useRef, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { AppText, Button, FormMessage, Icon, ScreenHeader } from '../../components';
import { readCurrentFix } from '../../location/useCurrentLocation';
import { LeafletMapView } from '../../map/LeafletMapView';
import type { MapView } from '../../map/protocol';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList, 'PickLocation'>;
const KATHMANDU = { lat: 27.7172, lng: 85.324 };

/** Choose a place by moving the map under a fixed crosshair. */
export function PickLocationScreen() {
  const navigation = useNavigation<Nav>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'PickLocation'>>();
  const start = params?.latitude !== undefined && params?.longitude !== undefined
    ? { lat: params.latitude, lng: params.longitude, zoom: 17 }
    : { ...KATHMANDU, zoom: 13 };

  const [view, setView] = useState<MapView>({ ...start, key: 0 });
  const [me, setMe] = useState<{ lat: number; lng: number } | null>(null);
  const [pin, setPin] = useState<{ lat: number; lng: number } | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [locating, setLocating] = useState(false);
  const asked = useRef(false);

  const locate = async () => {
    setLocating(true);
    setNotice(null);
    const fix = await readCurrentFix();
    setLocating(false);
    if (!fix) {
      setNotice('Could not read your location. Move the map by hand instead.');
      return;
    }
    setMe({ lat: fix.latitude, lng: fix.longitude });
    setView({ lat: fix.latitude, lng: fix.longitude, zoom: 18, key: Date.now() });
  };

  // With no starting point, begin at the phone's position if it is available.
  useEffect(() => {
    if (params?.latitude === undefined && !asked.current) {
      asked.current = true;
      void locate();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const confirm = () => {
    if (!pin) return;
    // popTo returns to the form that is already open (navigate would open a second one).
    navigation.popTo(
      'NewInspection',
      { picked: { latitude: Number(pin.lat.toFixed(6)), longitude: Number(pin.lng.toFixed(6)) } },
      { merge: true },
    );
  };

  return (
    <SafeAreaView style={styles.root} edges={['top', 'bottom']}>
      <View style={styles.top}>
        <ScreenHeader title="Choose on map" subtitle="Move the map until the cross is on the damage." onBack={() => navigation.goBack()} />
      </View>
      <View style={styles.mapArea}>
        <LeafletMapView mode="picker" view={view} me={me} onPin={setPin} />
        <Pressable
          onPress={locate}
          disabled={locating}
          accessibilityRole="button"
          accessibilityLabel="Go to my location"
          style={styles.locate}
        >
          <Icon name={locating ? 'progress-clock' : 'crosshairs-gps'} size={24} color="primary" />
        </Pressable>
      </View>
      <View style={styles.bar}>
        {notice && <FormMessage tone="info" message={notice} />}
        <View style={styles.coords}>
          <Icon name="map-marker-outline" size={22} color="secondary" />
          <AppText variant="code">{pin ? `${pin.lat.toFixed(6)}, ${pin.lng.toFixed(6)}` : 'Loading map…'}</AppText>
        </View>
        <Button label="Use this location" fullWidth disabled={!pin} onPress={confirm} />
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.background },
  top: { paddingHorizontal: spacing.lg },
  mapArea: { flex: 1, borderTopWidth: 1, borderTopColor: colors.border },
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
  bar: { gap: spacing.md, padding: spacing.lg, backgroundColor: colors.surface, borderTopWidth: 1, borderTopColor: colors.primary },
  coords: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
});
