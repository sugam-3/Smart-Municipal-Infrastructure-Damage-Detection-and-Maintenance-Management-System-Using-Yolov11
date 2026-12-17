import * as ImagePicker from 'expo-image-picker';

import type { PickedPhoto } from '../api/inspections';

export type PhotoResult = { photo?: PickedPhoto; error?: string };

const MIN_SIDE = 200; // the server refuses anything smaller

function fromResult(result: ImagePicker.ImagePickerResult): PhotoResult {
  if (result.canceled) return {};
  const asset = result.assets[0];
  if (Math.min(asset.width, asset.height) < MIN_SIDE) {
    return { error: `The photo is too small. Use one that is at least ${MIN_SIDE} pixels on each side.` };
  }
  return {
    photo: {
      uri: asset.uri,
      width: asset.width,
      height: asset.height,
      fileName: asset.fileName ?? 'photo.jpg',
    },
  };
}

// quality below 1 makes the picker save a JPEG, which the server accepts on every phone.
const OPTIONS = { mediaTypes: ['images'] as ImagePicker.MediaType[], quality: 0.8, allowsEditing: false };

export async function takePhoto(): Promise<PhotoResult> {
  const permission = await ImagePicker.requestCameraPermissionsAsync();
  if (!permission.granted) {
    return {
      error: 'Camera access is turned off. Allow it in Settings, or choose a photo from the gallery.',
    };
  }
  return fromResult(await ImagePicker.launchCameraAsync(OPTIONS));
}

export async function choosePhoto(): Promise<PhotoResult> {
  return fromResult(await ImagePicker.launchImageLibraryAsync({ ...OPTIONS, allowsMultipleSelection: false }));
}
