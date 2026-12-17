import { useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { register } from '../../api/auth';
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
import {
  checkEmail,
  checkName,
  checkPassword,
  checkPhone,
  checkSamePassword,
} from '../../auth/validation';
import type { RootStackParamList } from '../../navigation/types';
import { spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList, 'Register'>;
type Errors = Partial<Record<'name' | 'email' | 'phone' | 'password' | 'again', string | null>>;

export function RegisterScreen() {
  const navigation = useNavigation<Nav>();
  const emailRef = useRef<FieldHandle>(null);
  const phoneRef = useRef<FieldHandle>(null);
  const passwordRef = useRef<FieldHandle>(null);
  const againRef = useRef<FieldHandle>(null);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [again, setAgain] = useState('');
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit() {
    const found: Errors = {
      name: checkName(name),
      email: checkEmail(email),
      phone: checkPhone(phone),
      password: checkPassword(password),
      again: checkSamePassword(password, again),
    };
    setErrors(found);
    setFormError(null);
    if (Object.values(found).some(Boolean)) return;

    setBusy(true);
    try {
      await register({
        full_name: name.trim(),
        email: email.trim().toLowerCase(),
        password,
        phone: phone.trim() || undefined,
      });
      navigation.replace('PendingApproval', { reason: 'registered' });
    } catch (error) {
      const failure = parseApiError(error);
      const fromServer = failure.fields;
      if (Object.keys(fromServer).length > 0) {
        setErrors({
          name: fromServer.full_name?.[0],
          email: fromServer.email?.[0],
          phone: fromServer.phone?.[0],
          password: fromServer.password?.[0],
        });
        setFormError(failure.code === 'email_taken' ? null : failure.message);
      } else {
        setFormError(failure.message);
      }
      setBusy(false);
    }
  }

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader
        title="Request an account"
        subtitle="An administrator approves new accounts"
        onBack={() => navigation.goBack()}
      />

      <View style={styles.form}>
        {formError ? <FormMessage tone="error" message={formError} /> : null}

        <TextField
          label="Full name"
          value={name}
          onChangeText={setName}
          error={errors.name}
          autoComplete="name"
          textContentType="name"
          returnKeyType="next"
          onSubmitEditing={() => emailRef.current?.focus()}
          editable={!busy}
        />
        <TextField
          label="Email"
          value={email}
          onChangeText={setEmail}
          error={errors.email}
          inputRef={emailRef}
          keyboardType="email-address"
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="email"
          textContentType="emailAddress"
          returnKeyType="next"
          onSubmitEditing={() => phoneRef.current?.focus()}
          editable={!busy}
        />
        <TextField
          label="Phone (optional)"
          value={phone}
          onChangeText={setPhone}
          error={errors.phone}
          hint="For example +977 98XXXXXXXX"
          inputRef={phoneRef}
          keyboardType="phone-pad"
          autoComplete="tel"
          textContentType="telephoneNumber"
          returnKeyType="next"
          onSubmitEditing={() => passwordRef.current?.focus()}
          editable={!busy}
        />
        <TextField
          label="Password"
          value={password}
          onChangeText={setPassword}
          error={errors.password}
          hint="At least 8 characters"
          secret
          inputRef={passwordRef}
          autoCapitalize="none"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="next"
          onSubmitEditing={() => againRef.current?.focus()}
          editable={!busy}
        />
        <TextField
          label="Repeat password"
          value={again}
          onChangeText={setAgain}
          error={errors.again}
          secret
          inputRef={againRef}
          autoCapitalize="none"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="go"
          onSubmitEditing={submit}
          editable={!busy}
        />
        <Button label="Send request" onPress={submit} loading={busy} fullWidth />
      </View>

      <View style={styles.alt}>
        <AppText color="textSecondary">Already approved?</AppText>
        <Button label="Sign in" variant="quiet" onPress={() => navigation.goBack()} />
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  form: { gap: spacing.lg, paddingTop: spacing.sm },
  alt: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs, marginTop: spacing.lg },
});
