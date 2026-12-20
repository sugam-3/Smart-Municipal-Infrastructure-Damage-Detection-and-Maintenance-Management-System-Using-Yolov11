import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { findNearby } from '../api/inspections';
import type { Inspection, NearbyInspection } from '../api/types';
import { CATEGORY_LABEL } from '../inspections/labels';
import { colors, spacing } from '../theme';
import { formatDate } from '../utils/format';
import { AppText } from './AppText';
import { Icon } from './Icon';
import { SectionHeader } from './SectionHeader';
import { SeverityIndicator } from './SeverityIndicator';

/** Same as the server's DUPLICATE_RADIUS_M. */
export const NEARBY_RADIUS_M = 15;

type Props = {
  latitude: number | null;
  longitude: number | null;
  category: Inspection['category'] | null;
  /** The inspection being looked at, so it does not list itself. */
  excludeId?: number;
  /** "section" draws its own heading and shows nothing when empty; "inline" is a short notice. */
  variant: 'section' | 'inline';
  onOpen: (id: number) => void;
};

/**
 * Lists inspections of the same kind already recorded within 15 m. It only advises: the engineer
 * decides whether it is the same damage. If the lookup fails it stays silent, because
 * saving an inspection must never depend on it.
 */
export function NearbyNotice({ latitude, longitude, category, excludeId, variant, onOpen }: Props) {
  const [items, setItems] = useState<NearbyInspection[]>([]);

  useEffect(() => {
    if (latitude === null || longitude === null || category === null) {
      setItems([]);
      return;
    }
    let current = true;
    // Wait a moment so typing coordinates does not send a request for every digit.
    const timer = setTimeout(() => {
      findNearby(latitude, longitude, category, excludeId)
        .then((found) => current && setItems(found))
        .catch(() => current && setItems([]));
    }, 500);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [latitude, longitude, category, excludeId]);

  if (items.length === 0) return null;

  const lead =
    variant === 'inline'
      ? `${items.length === 1 ? '1 inspection is' : `${items.length} inspections are`} already recorded within ${NEARBY_RADIUS_M} m. Check it is not the same damage.`
      : `Same kind of damage recorded within ${NEARBY_RADIUS_M} m of this point.`;

  return (
    <View accessibilityLiveRegion="polite">
      {variant === 'section' ? <SectionHeader label={`Possible duplicates (${items.length})`} /> : null}
      <AppText variant="meta" color="warning" style={styles.lead}>
        {lead}
      </AppText>
      {items.map((item) => (
        <Pressable
          key={item.id}
          onPress={() => onOpen(item.id)}
          accessibilityRole="button"
          accessibilityLabel={`${item.reference_code}, ${CATEGORY_LABEL[item.category]}, ${Math.round(item.distance_m)} metres away`}
          style={({ pressed }) => [styles.row, pressed && styles.pressed]}
        >
          <View style={styles.body}>
            <View style={styles.top}>
              <AppText variant="code">{item.reference_code}</AppText>
              <SeverityIndicator severity={item.overall_severity} />
            </View>
            <AppText variant="meta" color="textSecondary" numberOfLines={1}>
              {Math.round(item.distance_m)} m away · {item.address ?? CATEGORY_LABEL[item.category]} · {formatDate(item.created_at)}
            </AppText>
          </View>
          <Icon name="chevron-right" size={22} color="textSecondary" />
        </Pressable>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  lead: { paddingVertical: spacing.sm },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  pressed: { backgroundColor: colors.border },
  body: { flex: 1, gap: spacing.xs },
  top: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
});
