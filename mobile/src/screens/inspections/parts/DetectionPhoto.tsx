import { useState } from 'react';
import { Pressable, StyleSheet, View, type LayoutChangeEvent } from 'react-native';

import type { Detection } from '../../../api/types';
import { AppText, AuthImage } from '../../../components';
import { colors, severityColors } from '../../../theme';

type Props = {
  imagePath: string;
  /** Size of the stored photo; the boxes are in these pixels. */
  width: number;
  height: number;
  detections: Detection[];
  selectedId: number | null;
  onSelect: (id: number) => void;
};

/**
 * The photo with one numbered box per detection. Box positions are scaled from
 * the stored photo's pixels to whatever width the screen gives the photo.
 */
export function DetectionPhoto({ imagePath, width, height, detections, selectedId, onSelect }: Props) {
  const [shown, setShown] = useState(0);
  const scale = shown / width;
  const onLayout = (event: LayoutChangeEvent) => setShown(event.nativeEvent.layout.width);

  return (
    <View onLayout={onLayout} style={[styles.frame, { aspectRatio: width / height }]}>
      <AuthImage path={imagePath} style={StyleSheet.absoluteFill} accessibilityLabel="Inspection photo" />
      {shown > 0 &&
        detections.map((d, index) => {
          const tone = severityColors[d.severity];
          const selected = d.id === selectedId;
          return (
            <Pressable
              key={d.id}
              onPress={() => onSelect(d.id)}
              accessibilityRole="button"
              accessibilityLabel={`Detection ${index + 1}, ${d.class_name}, ${d.severity}`}
              style={[
                styles.box,
                {
                  left: d.bbox.x1 * scale,
                  top: d.bbox.y1 * scale,
                  width: (d.bbox.x2 - d.bbox.x1) * scale,
                  height: (d.bbox.y2 - d.bbox.y1) * scale,
                  borderColor: tone,
                  borderWidth: selected ? 4 : 2,
                },
              ]}
            >
              <View style={[styles.tag, { backgroundColor: tone }]}>
                <AppText variant="meta" color="onPrimary">
                  {index + 1}
                </AppText>
              </View>
            </Pressable>
          );
        })}
    </View>
  );
}

const styles = StyleSheet.create({
  frame: { width: '100%', backgroundColor: colors.border, overflow: 'hidden' },
  box: { position: 'absolute' },
  tag: { position: 'absolute', left: -2, top: -2, minWidth: 22, height: 20, alignItems: 'center', justifyContent: 'center' },
});
