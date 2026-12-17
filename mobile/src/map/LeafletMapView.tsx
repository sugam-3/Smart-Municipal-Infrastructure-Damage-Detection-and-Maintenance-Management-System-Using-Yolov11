import { useMemo, useRef } from 'react';
import { StyleSheet, View } from 'react-native';
import { WebView, type WebViewMessageEvent, type WebViewNavigation } from 'react-native-webview';

// The package declares WebView<P = undefined> and then intersects its props with P,
// which makes the props `never`. Naming a harmless type argument avoids that.
type Handle = WebView<object>;

import { buildMapHtml } from './leafletHtml';
import type { LeafletMapProps, ToMap } from './protocol';
import { useMapSync } from './useMapSync';

/**
 * The map on a phone: a WebView showing the Leaflet page. The leaflet script
 * and the tiles come from the internet, so the map stays blank without it.
 */
export function LeafletMapView(props: LeafletMapProps) {
  const webView = useRef<Handle>(null);
  const html = useMemo(() => buildMapHtml(props.mode), [props.mode]);
  const { receive } = useMapSync(props, (message: ToMap) => webView.current?.postMessage(JSON.stringify(message)));

  return (
    <View style={styles.fill}>
      <WebView<object>
        ref={webView}
        // The base address gives the tile server a proper Referer, as its usage policy asks.
        source={{ html, baseUrl: 'https://smart-municipal.local/' }}
        originWhitelist={['*']}
        javaScriptEnabled
        onMessage={(event: WebViewMessageEvent) => receive(event.nativeEvent.data)}
        // Stay on the map page: no link inside it may take the view somewhere else.
        onShouldStartLoadWithRequest={(request: WebViewNavigation) =>
          request.url.startsWith('about:') || request.url.startsWith('https://smart-municipal.local') || request.url.startsWith('data:')
        }
        setSupportMultipleWindows={false}
        overScrollMode="never"
        style={styles.fill}
      />
    </View>
  );
}

const styles = StyleSheet.create({ fill: { flex: 1 } });
