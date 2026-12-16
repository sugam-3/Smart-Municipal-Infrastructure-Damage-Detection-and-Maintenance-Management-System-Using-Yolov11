import { EmptyState, Screen, ScreenHeader } from '../components';

type Props = { title: string; plan: string };

/** Stands in for a screen that has not been built yet, and says so. */
export function PlaceholderScreen({ title, plan }: Props) {
  return (
    <Screen>
      <ScreenHeader title={title} />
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
