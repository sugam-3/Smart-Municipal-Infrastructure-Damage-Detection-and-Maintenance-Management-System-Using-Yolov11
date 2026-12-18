import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { getUser, updateUser } from '../../api/admin';
import { parseApiError } from '../../api/errors';
import type { Role, User } from '../../api/types';
import { useAuth } from '../../auth/AuthContext';
import { AppText, Button, FormMessage, Screen, ScreenHeader, SectionHeader, SegmentedControl, StatusLabel } from '../../components';
import { ROLE_LABEL, ROLE_OPTIONS } from '../../inspections/labels';
import type { RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';
import { confirm } from '../../utils/confirm';
import { formatDateTime } from '../../utils/format';

type Nav = NativeStackNavigationProp<RootStackParamList, 'UserDetail'>;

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

/** One account: approve it with a role, change the role, disable or re-enable it. */
export function UserDetailScreen() {
  const navigation = useNavigation<Nav>();
  const { params } = useRoute<RouteProp<RootStackParamList, 'UserDetail'>>();
  const { state } = useAuth();
  const myId = state.status === 'signedIn' ? state.user.id : null;
  const [user, setUser] = useState<User | null>(null);
  const [role, setRole] = useState<Role | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [roleError, setRoleError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = async () => {
    try {
      const loaded = await getUser(params.id);
      setUser(loaded);
      setRole(loaded.role);
      setError(null);
    } catch (failure) {
      setError(parseApiError(failure).message);
    }
  };
  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.id]);

  async function act(name: string, changes: { role?: Role; account_status?: 'active' | 'disabled' }) {
    setBusy(name);
    setActionError(null);
    try {
      const saved = await updateUser(params.id, changes);
      setUser(saved);
      setRole(saved.role);
    } catch (failure) {
      const parsed = parseApiError(failure);
      setActionError(parsed.fields?.role?.[0] ?? parsed.message);
    } finally {
      setBusy(null);
    }
  }

  const approve = async () => {
    if (!role) {
      setRoleError('Choose a role first.');
      return;
    }
    if (await confirm('Approve this account?', `${user?.full_name} will be able to sign in as ${ROLE_LABEL[role]}.`, 'Approve')) {
      await act('approve', { role, account_status: 'active' });
    }
  };
  const reject = async () => {
    if (await confirm('Reject this request?', 'The account is disabled and cannot sign in.', 'Reject')) {
      await act('reject', { account_status: 'disabled' });
    }
  };
  const saveRole = async () => {
    if (!role || !user) return;
    if (await confirm('Change role?', `${user.full_name} will become ${ROLE_LABEL[role]} and must sign in again.`, 'Change role')) {
      await act('role', { role });
    }
  };
  const disable = async () => {
    if (await confirm('Disable this account?', 'The person is signed out and cannot sign in until you enable it again.', 'Disable')) {
      await act('disable', { account_status: 'disabled' });
    }
  };
  const enable = async () => {
    if (!role) {
      setRoleError('Choose a role first.');
      return;
    }
    await act('enable', { role, account_status: 'active' });
  };

  const isMe = user !== null && user.id === myId;

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <ScreenHeader title="Account" subtitle={user?.full_name} onBack={() => navigation.goBack()} />
      {!user && !error && <ActivityIndicator color={colors.primary} style={styles.wait} />}
      {error && (
        <View style={styles.gap}>
          <FormMessage tone="error" message={error} />
          <Button label="Try again" variant="secondary" onPress={load} />
        </View>
      )}

      {user && (
        <>
          <View style={styles.summary}>
            <StatusLabel kind="account" status={user.account_status} />
            <AppText variant="label" color="textSecondary">
              {user.role ? ROLE_LABEL[user.role] : 'No role yet'}
            </AppText>
          </View>
          {actionError && (
            <View style={styles.gap}>
              <FormMessage tone="error" message={actionError} />
            </View>
          )}

          {user.account_status === 'pending' && (
            <>
              <SectionHeader label="Approve" />
              <View style={styles.gap}>
                <AppText color="textSecondary">Choose what this person may do, then approve the account.</AppText>
                <SegmentedControl<Role>
                  label="Role"
                  options={ROLE_OPTIONS}
                  value={role}
                  onChange={(value) => {
                    setRole(value);
                    setRoleError(null);
                  }}
                  error={roleError}
                />
                <Button label="Approve account" fullWidth onPress={approve} loading={busy === 'approve'} />
                <Button label="Reject request" variant="quiet" icon="close-circle-outline" onPress={reject} disabled={busy !== null} />
              </View>
            </>
          )}

          {user.account_status === 'active' && (
            <>
              <SectionHeader label="Manage" />
              <View style={styles.gap}>
                {isMe ? (
                  <AppText color="textSecondary">This is your own account. You cannot change your role or disable it.</AppText>
                ) : (
                  <>
                    <SegmentedControl<Role> label="Role" options={ROLE_OPTIONS} value={role} onChange={setRole} />
                    <Button
                      label="Save role"
                      variant="secondary"
                      onPress={saveRole}
                      disabled={role === user.role}
                      loading={busy === 'role'}
                    />
                    <Button label="Disable account" variant="quiet" icon="account-off-outline" onPress={disable} disabled={busy !== null} />
                  </>
                )}
              </View>
            </>
          )}

          {user.account_status === 'disabled' && (
            <>
              <SectionHeader label="Manage" />
              <View style={styles.gap}>
                <AppText color="textSecondary">This account cannot sign in. Enable it again with a role.</AppText>
                <SegmentedControl<Role>
                  label="Role"
                  options={ROLE_OPTIONS}
                  value={role}
                  onChange={(value) => {
                    setRole(value);
                    setRoleError(null);
                  }}
                  error={roleError}
                />
                <Button label="Enable account" variant="secondary" onPress={enable} loading={busy === 'enable'} />
              </View>
            </>
          )}

          <SectionHeader label="Details" />
          <Fact label="Name">
            <AppText>{user.full_name}</AppText>
          </Fact>
          <Fact label="Email">
            <AppText>{user.email}</AppText>
          </Fact>
          <Fact label="Phone">
            <AppText>{user.phone || 'Not given'}</AppText>
          </Fact>
          <Fact label="Requested">
            <AppText>{formatDateTime(user.created_at)}</AppText>
          </Fact>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  gap: { gap: spacing.md, paddingTop: spacing.md },
  wait: { marginTop: spacing.xl },
  summary: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingVertical: spacing.md },
  fact: {
    gap: 2,
    paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
});
