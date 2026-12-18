import { useNavigation, useRoute, type RouteProp } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, RefreshControl, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { listUsers } from '../../api/admin';
import type { User } from '../../api/types';
import { AppText, Button, EmptyState, FormMessage, Icon, ScreenHeader, StatusLabel, TabStrip, TextField } from '../../components';
import { usePagedList } from '../../hooks/usePagedList';
import { ROLE_LABEL } from '../../inspections/labels';
import type { AdminTabParamList, RootStackParamList } from '../../navigation/types';
import { colors, spacing } from '../../theme';

type Nav = NativeStackNavigationProp<RootStackParamList>;
type Filter = 'all' | 'pending' | 'active' | 'disabled';

const OPTIONS: { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'pending', label: 'Awaiting approval' },
  { value: 'active', label: 'Active' },
  { value: 'disabled', label: 'Disabled' },
];

function UserRow({ user, onPress }: { user: User; onPress: () => void }) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={`${user.full_name}, ${user.role ? ROLE_LABEL[user.role] : 'no role'}, ${user.account_status}`}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.body}>
        <AppText>{user.full_name}</AppText>
        <AppText variant="meta" color="textSecondary" numberOfLines={1}>
          {user.email}
        </AppText>
        <View style={styles.line}>
          <StatusLabel kind="account" status={user.account_status} />
          <AppText variant="meta" color="textSecondary">
            {user.role ? ROLE_LABEL[user.role] : 'No role yet'}
          </AppText>
        </View>
      </View>
      <Icon name="chevron-right" size={22} color="textSecondary" />
    </Pressable>
  );
}

/** Accounts: approve sign-ups, then open one to set its role or disable it. */
export function UsersScreen() {
  const navigation = useNavigation<Nav>();
  const route = useRoute<RouteProp<AdminTabParamList, 'Users'>>();
  const [filter, setFilter] = useState<Filter>('all');
  const [search, setSearch] = useState('');
  const [q, setQ] = useState('');

  const wanted = route.params?.status;
  useEffect(() => {
    if (wanted) setFilter(wanted);
  }, [wanted]);
  useEffect(() => {
    const timer = setTimeout(() => setQ(search.trim()), 400);
    return () => clearTimeout(timer);
  }, [search]);

  const filters = useMemo(
    () => ({ account_status: filter === 'all' ? undefined : filter, q: q || undefined }),
    [filter, q],
  );
  const list = usePagedList(filters, listUsers);

  const header = (
    <View>
      <ScreenHeader title="Users" subtitle={list.firstLoad ? undefined : `${list.total} ${list.total === 1 ? 'account' : 'accounts'}`} />
      <TextField label="Search" value={search} onChangeText={setSearch} hint="Name or email" autoCorrect={false} autoCapitalize="none" />
      <View style={styles.strip}>
        <TabStrip label="Account status" options={OPTIONS} value={filter} onChange={setFilter} />
      </View>
      {list.error && (
        <View style={styles.message}>
          <FormMessage tone="error" message={list.error} />
          <Button label="Try again" variant="secondary" onPress={list.reload} />
        </View>
      )}
    </View>
  );

  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <FlatList
        data={list.items}
        keyExtractor={(user) => String(user.id)}
        renderItem={({ item }) => <UserRow user={item} onPress={() => navigation.navigate('UserDetail', { id: item.id })} />}
        ListHeaderComponent={header}
        ListEmptyComponent={
          list.firstLoad ? (
            <ActivityIndicator color={colors.primary} style={styles.wait} />
          ) : list.error ? (
            <View />
          ) : (
            <EmptyState icon="account-search-outline" title="No accounts" message="No account matches this filter." />
          )
        }
        ListFooterComponent={list.loadingMore ? <ActivityIndicator color={colors.primary} style={styles.wait} /> : <View />}
        onEndReached={list.loadMore}
        onEndReachedThreshold={0.4}
        refreshControl={<RefreshControl refreshing={list.refreshing} onRefresh={list.refresh} />}
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={styles.content}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.background },
  content: { paddingHorizontal: spacing.lg, paddingBottom: spacing.xl },
  strip: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  message: { gap: spacing.md, paddingVertical: spacing.md },
  wait: { marginTop: spacing.xl },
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
  line: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
});
