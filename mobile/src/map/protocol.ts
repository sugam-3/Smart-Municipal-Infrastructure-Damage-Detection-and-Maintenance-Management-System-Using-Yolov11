/** What the app and the map page say to each other. Both sides speak JSON text. */

export type MapMarker = {
  id: number;
  lat: number;
  lng: number;
  color: string;
  /** One character inside the marker: L, M, H, C or a dash. */
  letter: string;
};

export type Bounds = { minLat: number; minLng: number; maxLat: number; maxLng: number };

/** Moves the map. Change `key` to send the same place again. */
export type MapView = { lat: number; lng: number; zoom?: number; key: number };

export type LeafletMapProps = {
  /** markers: show records and select one. picker: the centre of the map is the chosen point. */
  mode: 'markers' | 'picker';
  markers?: MapMarker[];
  /** Change this number to make the map zoom to fit all markers. */
  fitKey?: number;
  selectedId?: number | null;
  view?: MapView;
  /** The phone's own position, drawn as a ring. */
  me?: { lat: number; lng: number } | null;
  onSelect?: (id: number) => void;
  onDeselect?: () => void;
  onMoved?: (event: { bounds: Bounds; zoom: number; user: boolean }) => void;
  onPin?: (point: { lat: number; lng: number }) => void;
};

export type ToMap =
  | { type: 'markers'; markers: MapMarker[]; fit: boolean }
  | { type: 'select'; id: number | null }
  | { type: 'view'; lat: number; lng: number; zoom?: number }
  | { type: 'me'; point: { lat: number; lng: number } | null };

export type FromMap =
  | { type: 'ready' }
  | { type: 'select'; id: number }
  | { type: 'deselect' }
  | { type: 'moved'; bounds: Bounds; zoom: number; user: boolean }
  | { type: 'pin'; lat: number; lng: number };
