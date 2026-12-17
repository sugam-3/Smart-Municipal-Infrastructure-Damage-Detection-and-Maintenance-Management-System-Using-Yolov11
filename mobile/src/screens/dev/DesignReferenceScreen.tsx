import { useNavigation } from '@react-navigation/native';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import {
  AppText,
  Button,
  EmptyState,
  FormMessage,
  ListRow,
  Screen,
  ScreenHeader,
  SectionHeader,
  SeverityIndicator,
  StatBlock,
  StatusLabel,
  TextField,
} from '../../components';
import { colors, radius, severityColors, spacing, textStyles, type TextVariant } from '../../theme';

const TYPE_SAMPLES: [TextVariant, string][] = [
  ['title', 'Title 22/28'],
  ['heading', 'Heading 17/24'],
  ['body', 'Body 15/22'],
  ['label', 'Label 13/18'],
  ['meta', 'Metadata 12/16'],
  ['stat', '128'],
  ['code', 'INS-2026-0042'],
];

const noop = () => {};

function Swatch({ name, hex }: { name: string; hex: string }) {
  return (
    <View style={styles.swatchRow}>
      <View style={[styles.swatch, { backgroundColor: hex }]} />
      <AppText style={styles.grow}>{name}</AppText>
      <AppText variant="code" color="textSecondary">
        {hex}
      </AppText>
    </View>
  );
}

export function DesignReferenceScreen() {
  const navigation = useNavigation();
  const [sample, setSample] = useState('');
  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="Design system" subtitle="Reference for review" onBack={() => navigation.goBack()} />

      <SectionHeader label="Colour" />
      {Object.entries(colors)
        .filter(([name]) => name !== 'onPrimary')
        .map(([name, hex]) => (
          <Swatch key={name} name={name} hex={hex} />
        ))}
      {Object.entries(severityColors).map(([name, hex]) => (
        <Swatch key={name} name={`severity ${name}`} hex={hex} />
      ))}

      <SectionHeader label="Type" />
      {TYPE_SAMPLES.map(([variant, sample]) => (
        <View key={variant} style={styles.typeRow}>
          <AppText variant={variant}>{sample}</AppText>
          <AppText variant="meta" color="textSecondary">
            {variant} {textStyles[variant].fontSize}/{textStyles[variant].lineHeight}
          </AppText>
        </View>
      ))}

      <SectionHeader label="Buttons" />
      <View style={styles.stack}>
        <Button label="Primary" onPress={noop} icon="plus" />
        <Button label="Secondary" onPress={noop} variant="secondary" />
        <Button label="Quiet" onPress={noop} variant="quiet" />
        <Button label="Disabled" onPress={noop} disabled />
        <Button label="Saving" onPress={noop} loading />
        <Button label="Full width" onPress={noop} variant="secondary" fullWidth />
      </View>

      <SectionHeader label="Form fields" />
      <View style={styles.stack}>
        <TextField label="Normal" value={sample} onChangeText={setSample} hint="A hint sits below the field" />
        <TextField label="With an error" value="abc" onChangeText={noop} error="Enter a valid email address." />
        <TextField label="Password" value="secret123" onChangeText={noop} secret />
        <FormMessage tone="error" message="Email or password is incorrect." />
        <FormMessage tone="info" message="Your session ended. Sign in again." />
      </View>

      <SectionHeader label="Severity" />
      <View style={styles.stack}>
        {['Low', 'Medium', 'High', 'Critical', null].map((level) => (
          <SeverityIndicator key={String(level)} severity={level} />
        ))}
      </View>

      <SectionHeader label="Status" />
      <View style={styles.stack}>
        {['submitted', 'processing', 'completed', 'failed', 'reviewed'].map((s) => (
          <StatusLabel key={s} kind="inspection" status={s} />
        ))}
        {['pending', 'assigned', 'in_progress', 'completed', 'cancelled'].map((s) => (
          <StatusLabel key={`t-${s}`} kind="task" status={s} />
        ))}
      </View>

      <SectionHeader label="Figures" />
      <View style={styles.stats}>
        <StatBlock value={12} label="This month" />
        <StatBlock value={3} label="Awaiting review" />
        <StatBlock value={1} label="Overdue" />
      </View>

      <SectionHeader label="Ruled list" />
      <ListRow
        mono
        title="INS-2026-0042"
        meta="Putalisadak, Ward 10"
        right={<SeverityIndicator severity="High" />}
        onPress={noop}
      />
      <ListRow
        mono
        title="MT-2026-0007"
        meta="Due 10 Jan 2027"
        right={<StatusLabel kind="task" status="in_progress" />}
        onPress={noop}
      />
      <ListRow title="A row without an action" meta="Rows are separated by a thin rule, not boxed in cards." />

      <SectionHeader label="Empty state" />
      <EmptyState
        icon="clipboard-text-outline"
        title="No inspections yet"
        message="Inspections you record will appear here."
        actionLabel="New inspection"
        onAction={noop}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  grow: { flex: 1 },
  swatchRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingVertical: spacing.sm },
  swatch: {
    width: 32,
    height: 32,
    borderRadius: radius.sm,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border,
  },
  typeRow: { paddingVertical: spacing.sm, gap: 2 },
  stack: { gap: spacing.md, paddingTop: spacing.md },
  stats: { flexDirection: 'row', gap: spacing.lg, paddingTop: spacing.md },
});
