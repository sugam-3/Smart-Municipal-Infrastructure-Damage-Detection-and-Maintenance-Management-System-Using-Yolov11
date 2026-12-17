import { useCallback, useEffect, useRef, useState } from 'react';

import type { FromMap, LeafletMapProps, ToMap } from './protocol';

/**
 * Shared by the phone and browser versions of the map: sends the props to the
 * page once it says it is ready, and turns what the page says into callbacks.
 */
export function useMapSync(props: LeafletMapProps, post: (message: ToMap) => void) {
  const [ready, setReady] = useState(false);
  const callbacks = useRef(props);
  callbacks.current = props;

  useEffect(() => {
    if (ready && props.markers) post({ type: 'markers', markers: props.markers, fit: false });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, props.markers]);

  // Fitting waits for the markers sent with it, so they go out together.
  const fitSent = useRef<number | undefined>(undefined);
  useEffect(() => {
    if (!ready || !props.markers || props.fitKey === undefined || fitSent.current === props.fitKey) return;
    fitSent.current = props.fitKey;
    post({ type: 'markers', markers: props.markers, fit: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, props.fitKey, props.markers]);

  useEffect(() => {
    if (ready) post({ type: 'select', id: props.selectedId ?? null });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, props.selectedId]);

  useEffect(() => {
    if (ready && props.view) post({ type: 'view', lat: props.view.lat, lng: props.view.lng, zoom: props.view.zoom });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, props.view?.key]);

  useEffect(() => {
    if (ready) post({ type: 'me', point: props.me ?? null });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, props.me?.lat, props.me?.lng]);

  const receive = useCallback((raw: unknown) => {
    if (typeof raw !== 'string') return;
    let message: FromMap;
    try {
      message = JSON.parse(raw) as FromMap;
    } catch {
      return;
    }
    const cb = callbacks.current;
    if (message.type === 'ready') setReady(true);
    else if (message.type === 'select') cb.onSelect?.(message.id);
    else if (message.type === 'deselect') cb.onDeselect?.();
    else if (message.type === 'moved') cb.onMoved?.({ bounds: message.bounds, zoom: message.zoom, user: message.user });
    else if (message.type === 'pin') cb.onPin?.({ lat: message.lat, lng: message.lng });
  }, []);

  return { receive };
}
