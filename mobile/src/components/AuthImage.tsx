import { useEffect, useState } from 'react';
import { Image, Platform, type ImageStyle, type StyleProp } from 'react-native';

import { getAuthToken, serverUrl } from '../api/client';

type Props = {
  /** Server path such as /api/images/9. */
  path: string;
  style?: StyleProp<ImageStyle>;
  accessibilityLabel?: string;
};

/** Native: the image request carries the sign-in token as a header. */
function NativeAuthImage({ path, style, accessibilityLabel }: Props) {
  return (
    <Image
      source={{ uri: serverUrl(path), headers: { Authorization: `Bearer ${getAuthToken()}` } }}
      style={style}
      resizeMode="cover"
      accessibilityLabel={accessibilityLabel}
    />
  );
}

/** Browsers cannot add headers to an image, so the file is fetched first. */
function WebAuthImage({ path, style, accessibilityLabel }: Props) {
  const [uri, setUri] = useState<string | null>(null);
  useEffect(() => {
    let url: string | null = null;
    let cancelled = false;
    fetch(serverUrl(path), { headers: { Authorization: `Bearer ${getAuthToken()}` } })
      .then((response) => response.blob())
      .then((blob) => {
        if (cancelled) return;
        url = URL.createObjectURL(blob);
        setUri(url);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [path]);
  return uri ? (
    <Image source={{ uri }} style={style} resizeMode="cover" accessibilityLabel={accessibilityLabel} />
  ) : null;
}

/** A photo that lives behind the server's login. */
export function AuthImage(props: Props) {
  return Platform.OS === 'web' ? <WebAuthImage {...props} /> : <NativeAuthImage {...props} />;
}
