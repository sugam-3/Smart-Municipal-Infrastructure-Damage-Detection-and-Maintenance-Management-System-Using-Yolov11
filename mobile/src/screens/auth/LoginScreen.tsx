import { useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { api } from '../../api/client';
import { parseApiError } from '../../api/errors';
import {
  AppText,
  Button,
  FormMessage,
  Screen,
  ScreenHeader,
  TextField,
  type FieldHandle,
} from '../../components';
import { useAuth } from '../../auth/AuthContext';
import { checkEmail } from '../../auth/validation';
import type { RootStackParamList } from '../../navigation/types';
import { spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList, 'Login'>;

export function LoginScreen() {
  const navigation = useNavigation<Nav>();
  const { signIn, notice } = useAuth();
  const passwordRef = useRef<FieldHandle>(null);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [emailError, setEmailError] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit() {
    const emailProblem = checkEmail(email);
    const passwordProblem = password ? null : 'Enter your password.';
    setEmailError(emailProblem);
    setPasswordError(passwordProblem);
    setFormError(null);
    if (emailProblem || passwordProblem) return;

    setBusy(true);
    try {
      await signIn(email.trim().toLowerCase(), password);
      // On success the navigator switches to the user's role by itself.
    } catch (error) {
      const failure = parseApiError(error);
      if (failure.code === 'account_pending') {
        navigation.navigate('PendingApproval', { reason: 'pending' });
      } else {
        setFormError(failure.message);
      }
      setBusy(false);
    }
  }

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="Smart Municipal" subtitle="Infrastructure damage inspection and maintenance" />

      <View style={styles.form}>
        {notice && !formError ? <FormMessage tone="info" message={notice} /> : null}
        {formError ? <FormMessage tone="error" message={formError} /> : null}

        <TextField
          label="Email"
          value={email}
          onChangeText={setEmail}
          error={emailError}
          keyboardType="email-address"
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="email"
          textContentType="emailAddress"
          returnKeyType="next"
          onSubmitEditing={() => passwordRef.current?.focus()}
          editable={!busy}
        />
        <TextField
          label="Password"
          value={password}
          onChangeText={setPassword}
          error={passwordError}
          secret
          inputRef={passwordRef}
          autoCapitalize="none"
          autoComplete="current-password"
          textContentType="password"
          returnKeyType="go"
          onSubmitEditing={submit}
          editable={!busy}
        />
        <Button label="Sign in" onPress={submit} loading={busy} fullWidth />
      </View>

      <View style={styles.alt}>
        <AppText color="textSecondary">New here?</AppText>
        <Button label="Request an account" variant="quiet" onPress={() => navigation.navigate('Register')} />
      </View>

      {__DEV__ && (
        <View style={styles.dev}>
          <AppText variant="meta" color="textSecondary">
            Development build · server {String(api.defaults.baseURL)}
          </AppText>
          <Button label="Design system" variant="quiet" onPress={() => navigation.navigate('DesignReference')} />
        </View>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  form: { gap: spacing.lg, paddingTop: spacing.lg },
  alt: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs, marginTop: spacing.lg },
  dev: { marginTop: spacing.xxl, gap: spacing.xs },
});
