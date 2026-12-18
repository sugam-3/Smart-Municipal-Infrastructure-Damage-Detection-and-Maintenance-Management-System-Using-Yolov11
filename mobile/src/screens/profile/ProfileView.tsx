import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { changePassword, updateProfile } from '../../api/auth';
import { parseApiError } from '../../api/errors';
import { useAuth } from '../../auth/AuthContext';
import { checkName, checkPassword, checkPhone, checkSamePassword } from '../../auth/validation';
import { AppText, Button, FormMessage, Screen, ScreenHeader, SectionHeader, StatusLabel, TextField } from '../../components';
import { ROLE_LABEL } from '../../inspections/labels';
import { spacing, colors } from '../../theme';
import { confirm } from '../../utils/confirm';
import { formatDate } from '../../utils/format';

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <View style={styles.fact}>
      <AppText variant="meta" color="textSecondary">
        {label}
      </AppText>
      {children}
    </View>
  );
}

type Mode = null | 'details' | 'password';

/** Your account: details, change password, sign out. Used by every role. */
export function ProfileView({ onBack }: { onBack?: () => void }) {
  const { state, signOut, updateSession } = useAuth();
  const user = state.status === 'signedIn' ? state.user : null;
  const [mode, setMode] = useState<Mode>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [nameError, setNameError] = useState<string | null>(null);
  const [phoneError, setPhoneError] = useState<string | null>(null);

  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [again, setAgain] = useState('');
  const [errors, setErrors] = useState<{ current?: string; next?: string; again?: string }>({});

  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  if (!user) return null;

  const open = (next: Mode) => {
    setMessage(null);
    setFormError(null);
    if (next === 'details') {
      setName(user.full_name);
      setPhone(user.phone ?? '');
      setNameError(null);
      setPhoneError(null);
    }
    if (next === 'password') {
      setCurrent('');
      setNext('');
      setAgain('');
      setErrors({});
    }
    setMode(next);
  };

  const saveDetails = async () => {
    const n = checkName(name);
    const p = checkPhone(phone);
    setNameError(n);
    setPhoneError(p);
    if (n || p) return;
    setBusy(true);
    setFormError(null);
    try {
      const saved = await updateProfile({ full_name: name.trim(), phone: phone.trim() || null });
      await updateSession(saved);
      setMode(null);
      setMessage('Your details were saved.');
    } catch (failure) {
      const parsed = parseApiError(failure);
      setNameError(parsed.fields?.full_name?.[0] ?? null);
      setPhoneError(parsed.fields?.phone?.[0] ?? null);
      if (!parsed.fields) setFormError(parsed.message);
    } finally {
      setBusy(false);
    }
  };

  const savePassword = async () => {
    const found = {
      current: current ? undefined : 'Enter your current password.',
      next: checkPassword(next) ?? (next === current && current ? 'Choose a password different from the current one.' : undefined),
      again: checkSamePassword(next, again) ?? undefined,
    };
    setErrors(found);
    if (found.current || found.next || found.again) return;
    setBusy(true);
    setFormError(null);
    try {
      const result = await changePassword(current, next);
      // Every other sign-in is ended, so keep this one going with the new token.
      await updateSession(result.user, result.access_token);
      setMode(null);
      setMessage('Your password was changed. Other devices were signed out.');
    } catch (failure) {
      const parsed = parseApiError(failure);
      const field = parsed.fields?.current_password?.[0] ?? null;
      if (field) setErrors({ current: field });
      else if (parsed.fields?.new_password?.[0]) setErrors({ next: parsed.fields.new_password[0] });
      else setFormError(parsed.message);
    } finally {
      setBusy(false);
    }
  };

  const leave = async () => {
    if (await confirm('Sign out?', 'You will need your password to sign in again.', 'Sign out')) await signOut();
  };

  return (
    <Screen scroll edges={['top']}>
      <ScreenHeader title="Profile" subtitle={user.full_name} onBack={onBack} />
      {message && (
        <View style={styles.gap}>
          <FormMessage tone="info" message={message} />
        </View>
      )}

      <SectionHeader label="Account" />
      <Fact label="Role">
        <AppText>{user.role ? ROLE_LABEL[user.role] : 'No role yet'}</AppText>
      </Fact>
      <Fact label="Status">
        <StatusLabel kind="account" status={user.account_status} />
      </Fact>
      <Fact label="Email">
        <AppText>{user.email}</AppText>
      </Fact>
      <Fact label="Name">
        <AppText>{user.full_name}</AppText>
      </Fact>
      <Fact label="Phone">
        <AppText>{user.phone || 'Not given'}</AppText>
      </Fact>
      <Fact label="Member since">
        <AppText>{formatDate(user.created_at)}</AppText>
      </Fact>

      {mode === null && (
        <View style={styles.actions}>
          <Button label="Edit name and phone" variant="secondary" icon="pencil-outline" onPress={() => open('details')} />
          <Button label="Change password" variant="secondary" icon="lock-outline" onPress={() => open('password')} />
        </View>
      )}

      {mode === 'details' && (
        <>
          <SectionHeader label="Edit details" />
          <View style={styles.form}>
            <TextField label="Full name" value={name} onChangeText={setName} error={nameError} autoCapitalize="words" maxLength={120} />
            <TextField
              label="Phone (optional)"
              value={phone}
              onChangeText={setPhone}
              error={phoneError}
              keyboardType="phone-pad"
              hint="Your email cannot be changed here."
            />
            {formError && <FormMessage tone="error" message={formError} />}
            <Button label="Save details" fullWidth onPress={saveDetails} loading={busy} />
            <Button label="Cancel" variant="quiet" onPress={() => setMode(null)} disabled={busy} />
          </View>
        </>
      )}

      {mode === 'password' && (
        <>
          <SectionHeader label="Change password" />
          <View style={styles.form}>
            <TextField label="Current password" value={current} onChangeText={setCurrent} error={errors.current} secret autoComplete="current-password" />
            <TextField label="New password" value={next} onChangeText={setNext} error={errors.next} secret hint="At least 8 characters" autoComplete="new-password" />
            <TextField label="New password again" value={again} onChangeText={setAgain} error={errors.again} secret autoComplete="new-password" />
            {formError && <FormMessage tone="error" message={formError} />}
            <Button label="Change password" fullWidth onPress={savePassword} loading={busy} />
            <Button label="Cancel" variant="quiet" onPress={() => setMode(null)} disabled={busy} />
          </View>
        </>
      )}

      <SectionHeader label="Session" />
      <View style={styles.actions}>
        <Button label="Sign out" variant="secondary" icon="logout" onPress={leave} />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  gap: { gap: spacing.md, paddingTop: spacing.md },
  actions: { gap: spacing.sm, paddingTop: spacing.lg, alignItems: 'flex-start' },
  form: { gap: spacing.lg, paddingTop: spacing.md },
  fact: {
    gap: 2,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
});
