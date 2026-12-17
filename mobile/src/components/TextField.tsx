import { useState, type ComponentRef, type RefObject } from 'react';
import { Pressable, StyleSheet, TextInput, View, type TextInputProps } from 'react-native';

import { colors, fonts, radius, spacing, TOUCH } from '../theme';
import { AppText } from './AppText';
import { Icon } from './Icon';

/** What a ref to one of these fields points at, so a screen can call focus(). */
export type FieldHandle = ComponentRef<typeof TextInput>;

type Props = {
  label: string;
  value: string;
  onChangeText: (text: string) => void;
  error?: string | null;
  hint?: string;
  /** Hides the text and adds a show/hide control. */
  secret?: boolean;
  inputRef?: RefObject<FieldHandle | null>;
} & Pick<
  TextInputProps,
  | 'keyboardType'
  | 'autoCapitalize'
  | 'autoComplete'
  | 'textContentType'
  | 'returnKeyType'
  | 'onSubmitEditing'
  | 'maxLength'
  | 'editable'
  | 'autoCorrect'
  | 'multiline'
>;

export function TextField({
  label,
  value,
  onChangeText,
  error,
  hint,
  secret = false,
  inputRef,
  ...input
}: Props) {
  const [focused, setFocused] = useState(false);
  const [hidden, setHidden] = useState(true);
  const borderColor = error ? colors.error : focused ? colors.primary : colors.border;

  return (
    <View style={styles.wrap}>
      <AppText variant="label">{label}</AppText>
      <View style={[styles.box, { borderColor, borderWidth: focused || error ? 2 : 1 }]}>
        <TextInput
          ref={inputRef}
          value={value}
          onChangeText={onChangeText}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          secureTextEntry={secret && hidden}
          accessibilityLabel={label}
          placeholderTextColor={colors.textSecondary}
          style={[styles.input, input.multiline && styles.multiline]}
          textAlignVertical={input.multiline ? 'top' : 'center'}
          {...input}
        />
        {secret && (
          <Pressable
            onPress={() => setHidden((h) => !h)}
            accessibilityRole="button"
            accessibilityLabel={hidden ? 'Show password' : 'Hide password'}
            style={styles.toggle}
          >
            <Icon name={hidden ? 'eye-outline' : 'eye-off-outline'} size={22} color="textSecondary" />
          </Pressable>
        )}
      </View>
      {error ? (
        <AppText variant="meta" color="error" accessibilityRole="text">
          {error}
        </AppText>
      ) : hint ? (
        <AppText variant="meta" color="textSecondary">
          {hint}
        </AppText>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: spacing.xs },
  box: {
    minHeight: TOUCH,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderRadius: radius.sm,
  },
  input: {
    flex: 1,
    minHeight: TOUCH - 4,
    paddingHorizontal: spacing.md,
    fontFamily: fonts.regular,
    fontSize: 15,
    color: colors.textPrimary,
  },
  multiline: { minHeight: 96, paddingTop: spacing.md, paddingBottom: spacing.md },
  toggle: { width: TOUCH, height: TOUCH - 4, alignItems: 'center', justifyContent: 'center' },
});
