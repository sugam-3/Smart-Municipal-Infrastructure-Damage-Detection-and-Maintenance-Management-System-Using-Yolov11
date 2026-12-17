import { useState } from 'react';

import { api } from '../api/client';
import { AppText, Button, EmptyState, Screen } from '../components';
import { useAuth } from '../auth/AuthContext';

/** Shown when a saved session exists but the server cannot be reached. */
export function UnreachableScreen() {
  const { retry, signOut } = useAuth();
  const [busy, setBusy] = useState(false);

  return (
    <Screen edges={['top', 'bottom']}>
      <EmptyState
        icon="lan-disconnect"
        title="Cannot reach the server"
        message="Check that you are online and that the server is running, then try again."
      />
      {__DEV__ && (
        <AppText variant="code" color="textSecondary" style={{ textAlign: 'center' }}>
          {String(api.defaults.baseURL)}
        </AppText>
      )}
      <Button
        label="Try again"
        fullWidth
        loading={busy}
        onPress={async () => {
          setBusy(true);
          await retry();
          setBusy(false);
        }}
      />
      <Button label="Sign out" variant="quiet" onPress={signOut} />
    </Screen>
  );
}
