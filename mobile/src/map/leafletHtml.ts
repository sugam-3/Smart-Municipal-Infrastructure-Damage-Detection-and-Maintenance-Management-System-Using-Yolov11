import { colors } from '../theme';

const LEAFLET = 'https://unpkg.com/leaflet@1.9.4/dist';

/**
 * Map tiles. The default is the public OpenStreetMap server, which is fine for development
 * and a demo but not for heavy use (https://operations.osmfoundation.org/policies/tiles/).
 * To use another provider, set EXPO_PUBLIC_TILE_URL in mobile/.env, for example
 * https://tiles.example.com/{z}/{x}/{y}.png, and keep its attribution requirements.
 */
const TILE_URL = process.env.EXPO_PUBLIC_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

/**
 * The page shown inside the map view. Leaflet draws OpenStreetMap tiles; the
 * app only sends it markers and listens to what the person taps.
 * `mode` is baked in so the page never has to guess what it is for.
 */
export function buildMapHtml(mode: 'markers' | 'picker'): string {
  return `<!doctype html>
<html><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<link rel="stylesheet" href="${LEAFLET}/leaflet.css">
<style>
  html, body, #map { margin: 0; height: 100%; width: 100%; background: ${colors.border}; }
  .leaflet-container { font-family: sans-serif; }
  .pin { box-sizing: border-box; width: 30px; height: 30px; color: #fff; font: 700 14px/26px sans-serif;
         text-align: center; border: 2px solid #fff; box-shadow: 0 0 0 1px rgba(20,32,43,.45); }
  .pin.sel { width: 36px; height: 36px; margin: -3px; line-height: 32px; border: 3px solid ${colors.textPrimary}; }
  .me { width: 18px; height: 18px; border: 3px solid ${colors.accent}; background: rgba(11,110,105,.25); border-radius: 50%; box-sizing: border-box; }
  #cross { position: absolute; left: 50%; top: 50%; width: 0; height: 0; z-index: 1000; pointer-events: none; }
  #cross i { position: absolute; background: ${colors.textPrimary}; box-shadow: 0 0 0 1.5px #fff; }
  #cross .h { left: -18px; top: -1px; width: 36px; height: 2px; }
  #cross .v { left: -1px; top: -18px; width: 2px; height: 36px; }
</style>
</head><body>
<div id="map"></div>
${mode === 'picker' ? '<div id="cross"><i class="h"></i><i class="v"></i></div>' : ''}
<script src="${LEAFLET}/leaflet.js"></script>
<script>
(function () {
  var MODE = ${JSON.stringify(mode)};
  function send(o) {
    var s = JSON.stringify(o);
    if (window.ReactNativeWebView) window.ReactNativeWebView.postMessage(s);
    else if (window.parent !== window) window.parent.postMessage(s, '*');
  }
  if (!window.L) { send({ type: 'ready' }); return; }

  var map = L.map('map', { zoomControl: true, attributionControl: false }).setView([27.7172, 85.324], 13);
  L.tileLayer(${JSON.stringify(TILE_URL)}, { maxZoom: 19 }).addTo(map);
  L.control.attribution({ prefix: false }).addAttribution('\\u00A9 OpenStreetMap contributors').addTo(map);

  var layer = L.layerGroup().addTo(map);
  var pins = {};      // id -> { marker, data }
  var selected = null;
  var meMarker = null;
  var programmatic = false;
  function quiet() { programmatic = true; setTimeout(function () { programmatic = false; }, 500); }

  function iconFor(m, isSelected) {
    return L.divIcon({
      className: '',
      html: '<div class="pin' + (isSelected ? ' sel' : '') + '" style="background:' + m.color + '">' + m.letter + '</div>',
      iconSize: [30, 30], iconAnchor: [15, 15]
    });
  }

  function setSelected(id) {
    if (selected !== null && pins[selected]) pins[selected].marker.setIcon(iconFor(pins[selected].data, false));
    selected = id;
    if (id !== null && pins[id]) {
      pins[id].marker.setIcon(iconFor(pins[id].data, true));
      pins[id].marker.setZIndexOffset(1000);
    }
  }

  function setMarkers(list, fit) {
    layer.clearLayers(); pins = {};
    var points = [];
    list.forEach(function (m) {
      var marker = L.marker([m.lat, m.lng], { icon: iconFor(m, m.id === selected), keyboard: false });
      marker.on('click', function () { send({ type: 'select', id: m.id }); });
      marker.addTo(layer);
      pins[m.id] = { marker: marker, data: m };
      points.push([m.lat, m.lng]);
    });
    if (selected !== null && !pins[selected]) selected = null;
    if (fit && points.length) {
      quiet();
      if (points.length === 1) map.setView(points[0], 16);
      else map.fitBounds(points, { padding: [40, 40], maxZoom: 17 });
    }
  }

  function setMe(point) {
    if (meMarker) { map.removeLayer(meMarker); meMarker = null; }
    if (point) {
      meMarker = L.marker([point.lat, point.lng], {
        icon: L.divIcon({ className: '', html: '<div class="me"></div>', iconSize: [18, 18], iconAnchor: [9, 9] }),
        interactive: false, keyboard: false
      }).addTo(map);
    }
  }

  map.on('click', function () { if (MODE === 'markers') send({ type: 'deselect' }); });
  map.on('moveend', function () {
    var b = map.getBounds(), c = map.getCenter();
    send({ type: 'moved', zoom: map.getZoom(), user: !programmatic,
           bounds: { minLat: b.getSouth(), minLng: b.getWest(), maxLat: b.getNorth(), maxLng: b.getEast() } });
    if (MODE === 'picker') send({ type: 'pin', lat: c.lat, lng: c.lng });
  });

  function handle(event) {
    var d;
    try { d = JSON.parse(typeof event.data === 'string' ? event.data : ''); } catch (e) { return; }
    if (d.type === 'markers') setMarkers(d.markers, d.fit);
    else if (d.type === 'select') {
      setSelected(d.id);
      if (d.id !== null && pins[d.id]) { quiet(); map.panTo(pins[d.id].marker.getLatLng()); }
    }
    else if (d.type === 'view') { quiet(); map.setView([d.lat, d.lng], d.zoom || map.getZoom()); }
    else if (d.type === 'me') setMe(d.point);
  }
  window.addEventListener('message', handle);
  document.addEventListener('message', handle);   // Android delivers here

  send({ type: 'ready' });
  if (MODE === 'picker') { var c0 = map.getCenter(); send({ type: 'pin', lat: c0.lat, lng: c0.lng }); }
})();
</script>
</body></html>`;
}
