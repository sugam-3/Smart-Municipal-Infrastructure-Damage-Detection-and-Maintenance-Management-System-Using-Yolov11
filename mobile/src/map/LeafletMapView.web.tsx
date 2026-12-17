import { useEffect, useMemo, useRef } from 'react';
import { StyleSheet, View } from 'react-native';

import { buildMapHtml } from './leafletHtml';
import type { LeafletMapProps, ToMap } from './protocol';
import { useMapSync } from './useMapSync';

/** The map in a browser (used for previews and tests): the same page in an iframe. */
export function LeafletMapView(props: LeafletMapProps) {
  const frame = useRef<HTMLIFrameElement>(null);
  const html = useMemo(() => buildMapHtml(props.mode), [props.mode]);
  const { receive } = useMapSync(props, (message: ToMap) =>
    frame.current?.contentWindow?.postMessage(JSON.stringify(message), '*'),
  );

  useEffect(() => {
    const listener = (event: MessageEvent) => {
      if (event.source === frame.current?.contentWindow) receive(event.data);
    };
    window.addEventListener('message', listener);
    return () => window.removeEventListener('message', listener);
  }, [receive]);

  return (
    <View style={styles.fill}>
      <iframe ref={frame} srcDoc={html} title="Map" style={{ border: 0, width: '100%', height: '100%' }} />
    </View>
  );
}

const styles = StyleSheet.create({ fill: { flex: 1 } });
