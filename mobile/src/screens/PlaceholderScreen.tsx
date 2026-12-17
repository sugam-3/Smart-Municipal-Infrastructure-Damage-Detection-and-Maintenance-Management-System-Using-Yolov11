import { useAuth } from '../auth/AuthContext';
import { Button, EmptyState, Screen, ScreenHeader } from '../components';

type Props = { title: string; plan: string };

const ROLE_NAMES = { engineer: 'Municipal Engineer', officer: 'Maintenance Officer', admin: 'Administrator' };

/** Stands in for a screen that has not been built yet, and says so. */
export function PlaceholderScreen({ title, plan }: Props) {
  const { state, signOut } = useAuth();
  const user = state.status === 'signedIn' ? state.user : null;
  const who = user ? `${user.full_name} · ${user.role ? ROLE_NAMES[user.role] : ''}` : undefined;

  return (
    <Screen>
      <ScreenHeader
        title={title}
        subtitle={who}
        // Temporary: the Profile screen will take over signing out.
        right={<Button label="Sign out" variant="quiet" icon="logout" onPress={signOut} />}
      />
      <EmptyState icon="progress-wrench" title="Not built yet" message={plan} />
    </Screen>
  );
}

/** Makes a screen component for a navigator. */
export function placeholder(title: string, plan: string) {
  return function Placeholder() {
    return <PlaceholderScreen title={title} plan={plan} />;
  };
}
