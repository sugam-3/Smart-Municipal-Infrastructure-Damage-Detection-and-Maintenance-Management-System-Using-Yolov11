import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import * as Crypto from 'expo-crypto';
import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Alert, Image, Linking, Platform, StyleSheet, View } from 'react-native';

import { createInspection, type PickedPhoto } from '../../api/inspections';
import { parseApiError } from '../../api/errors';
import type { Inspection } from '../../api/types';
import {
  AppText,
  Button,
  FormMessage,
  Icon,
  Screen,
  ScreenHeader,
  NearbyNotice,
  SectionHeader,
  SegmentedControl,
  TextField,
} from '../../components';
import { CATEGORY_OPTIONS } from '../../inspections/labels';
import { takePhoto, type PhotoResult } from '../../inspections/photo';
import { useCurrentLocation } from '../../location/useCurrentLocation';
import type { RootStackParamList } from '../../navigation/types';
import { colors, radius, spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList, 'NewInspection'>;
type Category = Inspection['category'];

const LOW_ACCURACY_M = 50;

/** Reads "27.7041" style text. Returns null when it is not a usable number. */
function parseCoordinate(text: string, limit: number): number | null {
  const value = Number(text.trim());
  return text.trim() !== '' && Number.isFinite(value) && Math.abs(value) <= limit ? value : null;
}

export function NewInspectionScreen() {
  const navigation = useNavigation<Nav>();
  const route = useRoute<RouteProp<RootStackParamList, 'NewInspection'>>();
  const { state: gps, refresh } = useCurrentLocation();

  const [photo, setPhoto] = useState<PickedPhoto | null>(null);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [category, setCategory] = useState<Category | null>(null);
  const [categoryError, setCategoryError] = useState<string | null>(null);
  const [manual, setManual] = useState(false);
  const [manualLat, setManualLat] = useState('');
  const [manualLng, setManualLng] = useState('');
  const [locationError, setLocationError] = useState<string | null>(null);
  const [ward, setWard] = useState('');
  const [wardError, setWardError] = useState<string | null>(null);
  const [address, setAddress] = useState('');
  const [notes, setNotes] = useState('');
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);

  // The same id is reused when the same form is sent again after a failure,
  // so a retried upload cannot create two inspections.
  const attempt = useRef<{ id: string; signature: string } | null>(null);
  const submitted = useRef(false);

  const dirty = Boolean(photo || category || ward || address || notes);
  useEffect(
    () =>
      navigation.addListener('beforeRemove', (event) => {
        if (Platform.OS === 'web' || submitted.current || !dirty) return;
        event.preventDefault();
        Alert.alert('Discard this inspection?', 'The photo and details you entered will be lost.', [
          { text: 'Keep editing', style: 'cancel' },
          { text: 'Discard', style: 'destructive', onPress: () => navigation.dispatch(event.data.action) },
        ]);
      }),
    [navigation, dirty],
  );

  // Back from "Choose on map" with a point: use it as the manual location.
  const picked = route.params?.picked;
  useEffect(() => {
    if (!picked) return;
    setManualLat(picked.latitude.toFixed(6));
    setManualLng(picked.longitude.toFixed(6));
    setLocationError(null);
    setManual(true);
  }, [picked]);

  // The point the inspection would be saved at, used to look for inspections already there.
  const manualLatitude = manual ? parseCoordinate(manualLat, 90) : null;
  const manualLongitude = manual ? parseCoordinate(manualLng, 180) : null;
  const point = manual
    ? manualLatitude !== null && manualLongitude !== null
      ? { latitude: manualLatitude, longitude: manualLongitude }
      : null
    : gps.status === 'ready'
      ? { latitude: gps.fix.latitude, longitude: gps.fix.longitude }
      : null;

  function chooseOnMap() {
    const latitude = manual ? parseCoordinate(manualLat, 90) : gps.status === 'ready' ? gps.fix.latitude : null;
    const longitude = manual ? parseCoordinate(manualLng, 180) : gps.status === 'ready' ? gps.fix.longitude : null;
    navigation.navigate(
      'PickLocation',
      latitude !== null && longitude !== null ? { latitude, longitude } : undefined,
    );
  }

  async function addPhoto(pick: () => Promise<PhotoResult>) {
    const result = await pick();
    if (result.error) setPhotoError(result.error);
    if (result.photo) {
      setPhoto(result.photo);
      setPhotoError(null);
    }
  }

  function startManual() {
    if (gps.status === 'ready') {
      setManualLat(gps.fix.latitude.toFixed(6));
      setManualLng(gps.fix.longitude.toFixed(6));
    }
    setLocationError(null);
    setManual(true);
  }

  async function submit() {
    setFormError(null);

    let latitude: number | null = null;
    let longitude: number | null = null;
    let accuracy: number | null = null;
    let locationProblem: string | null = null;
    if (manual) {
      latitude = parseCoordinate(manualLat, 90);
      longitude = parseCoordinate(manualLng, 180);
      if (latitude === null || longitude === null) {
        locationProblem = 'Enter latitude (-90 to 90) and longitude (-180 to 180) as decimal numbers.';
      }
    } else if (gps.status === 'ready') {
      ({ latitude, longitude } = gps.fix);
      accuracy = gps.fix.accuracy;
    } else {
      locationProblem = 'Wait for your location, or enter it manually.';
    }

    let wardNumber: number | undefined;
    let wardProblem: string | null = null;
    if (ward.trim()) {
      wardNumber = Number(ward.trim());
      if (!Number.isInteger(wardNumber) || wardNumber < 1 || wardNumber > 99) {
        wardProblem = 'Enter a ward number from 1 to 99.';
      }
    }

    const photoProblem = photo ? null : 'Add a photo of the damage.';
    const categoryProblem = category ? null : 'Choose what was inspected.';
    setPhotoError(photoProblem);
    setCategoryError(categoryProblem);
    setLocationError(locationProblem);
    setWardError(wardProblem);
    if (!photo || !category || latitude === null || longitude === null || locationProblem || wardProblem) return;

    const details = {
      category,
      latitude: Number(latitude.toFixed(6)),
      longitude: Number(longitude.toFixed(6)),
      location_source: manual ? ('manual' as const) : ('gps' as const),
      gps_accuracy_m: manual || accuracy === null ? undefined : Number(accuracy.toFixed(1)),
      ward_no: wardNumber,
      address: address.trim() || undefined,
      description: notes.trim() || undefined,
    };
    const signature = JSON.stringify([photo.uri, details]);
    if (attempt.current?.signature !== signature) {
      attempt.current = { id: Crypto.randomUUID(), signature };
    }

    setBusy(true);
    setProgress(0);
    try {
      const inspection = await createInspection(
        { ...details, client_request_id: attempt.current.id },
        photo,
        setProgress,
      );
      submitted.current = true;
      navigation.replace('InspectionDetail', { id: inspection.id, justSaved: true });
    } catch (error) {
      const failure = parseApiError(error);
      if (failure.fields.photo) setPhotoError(failure.fields.photo[0]);
      else setFormError(failure.message);
      setBusy(false);
    }
  }

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="New inspection" onBack={() => navigation.goBack()} />

      <SectionHeader label="Photo" />
      <View style={styles.block}>
        {photo ? (
          <>
            <Image
              source={{ uri: photo.uri }}
              style={[styles.preview, { aspectRatio: photo.width / photo.height }]}
              resizeMode="contain"
              accessibilityLabel="Photo of the damage"
            />
            <AppText variant="code" color="textSecondary">
              {photo.width} × {photo.height}
            </AppText>
            <View style={styles.row}>
              <Button label="Retake" variant="secondary" icon="camera-outline" disabled={busy} onPress={() => addPhoto(takePhoto)} />
              <Button label="Remove" variant="quiet" disabled={busy} onPress={() => setPhoto(null)} />
            </View>
          </>
        ) : (
          <View style={[styles.empty, photoError ? styles.emptyError : null]}>
            <Icon name="camera-outline" size={32} color="secondary" />
            <AppText color="textSecondary" style={styles.center}>
              Photograph the damage so it fills most of the frame.
            </AppText>
            <Button label="Take photo" variant="secondary" icon="camera-outline" fullWidth onPress={() => addPhoto(takePhoto)} />
          </View>
        )}
        {photoError ? (
          <AppText variant="meta" color="error">
            {photoError}
          </AppText>
        ) : null}
      </View>

      <SectionHeader label="What was inspected" />
      <View style={styles.block}>
        <SegmentedControl
          label="Category"
          options={CATEGORY_OPTIONS}
          value={category}
          onChange={(value) => {
            setCategory(value);
            setCategoryError(null);
          }}
          error={categoryError}
        />
        <AppText variant="meta" color="textSecondary">
          The category cannot be changed after damage detection has run.
        </AppText>
      </View>

      <SectionHeader label="Location" />
      <View style={styles.block}>
        {manual ? (
          <>
            <TextField
              label="Latitude"
              value={manualLat}
              onChangeText={setManualLat}
              keyboardType="decimal-pad"
              hint="Kathmandu is about 27.70"
              editable={!busy}
            />
            <TextField
              label="Longitude"
              value={manualLng}
              onChangeText={setManualLng}
              keyboardType="decimal-pad"
              hint="Kathmandu is about 85.32"
              editable={!busy}
            />
            <Button label="Choose on map" variant="secondary" icon="map-marker-outline" onPress={chooseOnMap} />
            <Button
              label="Use GPS instead"
              variant="quiet"
              icon="crosshairs-gps"
              onPress={() => {
                setManual(false);
                setLocationError(null);
                void refresh();
              }}
            />
          </>
        ) : (
          <>
            {gps.status === 'locating' && (
              <View style={styles.inline}>
                <ActivityIndicator color={colors.primary} />
                <AppText color="textSecondary">Finding your location…</AppText>
              </View>
            )}
            {gps.status === 'ready' && (
              <>
                <View style={styles.inline}>
                  <Icon name="crosshairs-gps" size={22} color="success" />
                  <View>
                    <AppText variant="code">
                      {gps.fix.latitude.toFixed(6)}, {gps.fix.longitude.toFixed(6)}
                    </AppText>
                    <AppText variant="meta" color="textSecondary">
                      {gps.fix.accuracy === null ? 'Accuracy unknown' : `Accuracy about ${Math.round(gps.fix.accuracy)} m`}
                    </AppText>
                  </View>
                </View>
                {gps.fix.accuracy !== null && gps.fix.accuracy > LOW_ACCURACY_M ? (
                  <FormMessage tone="info" message="The location is not very precise. Move to open ground and refresh, or enter it manually." />
                ) : null}
              </>
            )}
            {gps.status === 'denied' && (
              <FormMessage tone="error" message="Location access is turned off for this app. Allow it, or enter the location manually." />
            )}
            {gps.status === 'error' && <FormMessage tone="error" message={gps.message} />}
            <View style={styles.row}>
              {gps.status === 'denied' && !gps.canAskAgain ? (
                <Button label="Open settings" variant="secondary" icon="cog-outline" onPress={() => Linking.openSettings()} />
              ) : (
                <Button label={gps.status === 'ready' ? 'Refresh' : 'Try again'} variant="secondary" icon="refresh" disabled={gps.status === 'locating' || busy} onPress={refresh} />
              )}
              <Button label="Enter manually" variant="quiet" icon="pencil-outline" onPress={startManual} />
              <Button label="Choose on map" variant="quiet" icon="map-marker-outline" onPress={chooseOnMap} />
            </View>
          </>
        )}
        {locationError ? (
          <AppText variant="meta" color="error">
            {locationError}
          </AppText>
        ) : null}
        <NearbyNotice
          variant="inline"
          latitude={point?.latitude ?? null}
          longitude={point?.longitude ?? null}
          category={category}
          onOpen={(id) => navigation.navigate('InspectionDetail', { id })}
        />
      </View>

      <SectionHeader label="Details (optional)" />
      <View style={styles.block}>
        <TextField label="Ward" value={ward} onChangeText={setWard} error={wardError} keyboardType="number-pad" maxLength={2} editable={!busy} />
        <TextField label="Address or landmark" value={address} onChangeText={setAddress} maxLength={255} editable={!busy} />
        <TextField label="Notes" value={notes} onChangeText={setNotes} multiline maxLength={2000} hint="What you saw, and anything the repair crew should know" editable={!busy} />
      </View>

      <View style={styles.submit}>
        {formError ? <FormMessage tone="error" message={formError} /> : null}
        <Button label="Submit inspection" icon="send-outline" fullWidth loading={busy} onPress={submit} />
        {busy ? (
          <AppText variant="meta" color="textSecondary" style={styles.center}>
            {progress < 100 ? `Uploading photo… ${progress}%` : 'Analysing the photo…'}
          </AppText>
        ) : null}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  block: { gap: spacing.md, paddingTop: spacing.md },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  inline: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  center: { textAlign: 'center' },
  preview: {
    width: '100%',
    maxHeight: 360,
    backgroundColor: colors.surface,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border,
  },
  empty: {
    alignItems: 'center',
    gap: spacing.md,
    padding: spacing.lg,
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: colors.border,
    borderRadius: radius.sm,
    backgroundColor: colors.surface,
  },
  emptyError: { borderColor: colors.error },
  submit: { gap: spacing.md, marginTop: spacing.xl },
});
