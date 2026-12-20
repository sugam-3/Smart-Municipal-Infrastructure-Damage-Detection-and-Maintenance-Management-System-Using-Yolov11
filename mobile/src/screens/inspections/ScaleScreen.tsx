import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, View, type GestureResponderEvent, type LayoutChangeEvent } from 'react-native';

import { parseApiError } from '../../api/errors';
import { clearScale, getInspection, setScale } from '../../api/inspections';
import type { Inspection } from '../../api/types';
import { AppText, AuthImage, Button, FormMessage, Screen, ScreenHeader, SectionHeader, TextField } from '../../components';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';
import { confirm } from '../../utils/confirm';

type Nav = NativeStackNavigationProp<RootStackParamList, 'SetScale'>;
type Point = { x: number; y: number }; // pixels of the stored photo

const REFERENCES = [
  { label: 'A4 long side', mm: '297' },
  { label: 'A4 short side', mm: '210' },
  { label: '30 cm ruler', mm: '300' },
  { label: '1 m tape', mm: '1000' },
];
const MARK = 22;

/**
 * Sets the scale used to measure the damage: the engineer taps the two ends of an object of
 * known length that lies next to the damage, and types its real length.
 */
export function ScaleScreen() {
  const navigation = useNavigation<Nav>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'SetScale'>>();
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [points, setPoints] = useState<Point[]>([]);
  const [length, setLength] = useState('');
  const [shown, setShown] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lengthError, setLengthError] = useState<string | null>(null);

  useEffect(() => {
    getInspection(params.id)
      .then((record) => {
        setInspection(record);
        const cal = record.calibration;
        if (cal) {
          setPoints([{ x: cal.x1, y: cal.y1 }, { x: cal.x2, y: cal.y2 }]);
          setLength(String(cal.length_mm));
        }
      })
      .catch((failure) => setLoadError(parseApiError(failure).message));
  }, [params.id]);

  const photo = inspection?.images.find((image) => image.kind === 'inspection') ?? null;
  const factor = photo && shown > 0 ? shown / photo.width : 0; // screen pixels per photo pixel

  function tap(event: GestureResponderEvent) {
    if (!photo || factor === 0) return;
    // Phones give locationX/Y; a click in a web browser gives offsetX/Y instead.
    const native = event.nativeEvent as { locationX?: number; locationY?: number; offsetX?: number; offsetY?: number };
    const screenX = native.locationX ?? native.offsetX;
    const screenY = native.locationY ?? native.offsetY;
    if (screenX === undefined || screenY === undefined || !Number.isFinite(screenX) || !Number.isFinite(screenY)) return;
    const point = {
      x: Math.min(photo.width - 1, Math.max(0, Math.round(screenX / factor))),
      y: Math.min(photo.height - 1, Math.max(0, Math.round(screenY / factor))),
    };
    setError(null);
    // A third tap starts again, so a wrong mark is never stuck.
    setPoints((current) => (current.length === 1 ? [current[0], point] : [point]));
  }

  const spanPx = points.length === 2 ? Math.hypot(points[1].x - points[0].x, points[1].y - points[0].y) : 0;

  async function save() {
    if (!inspection) return;
    const mm = Number(length.replace(',', '.'));
    let blocked = false;
    if (points.length < 2) {
      setError('Tap the two ends of the reference object on the photo.');
      blocked = true;
    }
    if (!length.trim() || !Number.isFinite(mm) || mm < 10 || mm > 10000) {
      setLengthError('Enter the real length in millimetres, from 10 to 10000.');
      blocked = true;
    }
    if (blocked) return;
    setBusy(true);
    setError(null);
    try {
      await setScale(inspection.id, {
        x1: points[0].x, y1: points[0].y, x2: points[1].x, y2: points[1].y, length_mm: mm,
      });
      navigation.goBack();
    } catch (failure) {
      setError(parseApiError(failure).message);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!inspection) return;
    const ok = await confirm('Remove scale?', 'Sizes in millimetres will no longer be shown.', 'Remove');
    if (!ok) return;
    setBusy(true);
    try {
      await clearScale(inspection.id);
      navigation.goBack();
    } catch (failure) {
      setError(parseApiError(failure).message);
      setBusy(false);
    }
  }

  const onLayout = (event: LayoutChangeEvent) => setShown(event.nativeEvent.layout.width);
  const screenPoints = points.map((p) => ({ x: p.x * factor, y: p.y * factor }));

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="Set scale" subtitle={inspection?.reference_code} onBack={() => navigation.goBack()} />
      {loadError ? <FormMessage tone="error" message={loadError} /> : null}
      {!inspection && !loadError ? <ActivityIndicator color={colors.primary} style={styles.wait} /> : null}
      {inspection && !photo ? <FormMessage tone="error" message="This inspection has no photo." /> : null}

      {photo && (
        <>
          <View style={styles.block}>
            <AppText>
              Tap the two ends of an object of known length that lies flat next to the damage, such as an A4 sheet or a
              ruler. Then enter its real length.
            </AppText>
            <AppText variant="meta" color="textSecondary">
              Sizes are approximate. They are only close to true if the object and the damage are on the same surface
              and the photo was taken facing it straight on.
            </AppText>
          </View>

          <View
            onLayout={onLayout}
            style={[styles.frame, { aspectRatio: photo.width / photo.height }]}
          >
            <AuthImage path={photo.url} style={StyleSheet.absoluteFill} accessibilityLabel="Inspection photo" />
            <Pressable
              onPress={tap}
              accessibilityRole="button"
              accessibilityLabel="Photo. Tap to mark an end of the reference object."
              style={StyleSheet.absoluteFill}
            />
            {factor > 0 && screenPoints.length === 2 && <Line from={screenPoints[0]} to={screenPoints[1]} />}
            {factor > 0 &&
              screenPoints.map((p, index) => (
                <View key={index} pointerEvents="none" style={[styles.mark, { left: p.x - MARK / 2, top: p.y - MARK / 2 }]}>
                  <AppText variant="meta" color="onPrimary">
                    {index + 1}
                  </AppText>
                </View>
              ))}
          </View>

          <View style={styles.block} accessibilityLiveRegion="polite">
            <AppText variant="meta" color="textSecondary">
              {points.length === 0
                ? 'Tap the first end.'
                : points.length === 1
                  ? 'Tap the second end.'
                  : `Marked ${Math.round(spanPx)} px across the photo. Tap again to start over.`}
            </AppText>
          </View>

          <SectionHeader label="Real length" />
          <View style={styles.block}>
            <View style={styles.chips}>
              {REFERENCES.map((ref) => (
                <Button
                  key={ref.label}
                  label={`${ref.label} ${ref.mm} mm`}
                  variant={length === ref.mm ? 'primary' : 'secondary'}
                  onPress={() => {
                    setLength(ref.mm);
                    setLengthError(null);
                  }}
                />
              ))}
            </View>
            <TextField
              label="Length between the marks (mm)"
              value={length}
              onChangeText={(text) => {
                setLength(text);
                setLengthError(null);
              }}
              error={lengthError}
              keyboardType="decimal-pad"
              maxLength={7}
              editable={!busy}
            />
          </View>

          <View style={styles.block}>
            {error ? <FormMessage tone="error" message={error} /> : null}
            <Button label="Save scale" icon="ruler" fullWidth loading={busy} onPress={save} />
            {inspection?.calibration ? (
              <Button label="Remove scale" variant="quiet" icon="close" disabled={busy} onPress={remove} />
            ) : null}
          </View>
        </>
      )}
    </Screen>
  );
}

/** A thin line between two points on the photo. */
function Line({ from, to }: { from: Point; to: Point }) {
  const length = Math.hypot(to.x - from.x, to.y - from.y);
  const angle = (Math.atan2(to.y - from.y, to.x - from.x) * 180) / Math.PI;
  return (
    <View
      pointerEvents="none"
      style={[
        styles.line,
        { left: from.x, top: from.y - 1, width: length, transform: [{ rotate: `${angle}deg` }], transformOrigin: '0% 50%' },
      ]}
    />
  );
}

const styles = StyleSheet.create({
  wait: { marginTop: spacing.xl },
  block: { gap: spacing.md, paddingVertical: spacing.md },
  frame: { width: '100%', backgroundColor: colors.border, overflow: 'hidden' },
  mark: {
    position: 'absolute',
    width: MARK,
    height: MARK,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.accent,
    borderWidth: 2,
    borderColor: colors.surface,
  },
  line: { position: 'absolute', height: 2, backgroundColor: colors.accent },
  chips: { gap: spacing.sm },
});
