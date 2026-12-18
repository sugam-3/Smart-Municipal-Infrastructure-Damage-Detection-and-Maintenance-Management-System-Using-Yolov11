import { TaskList, type TaskOption } from './TaskList';

const OPTIONS: TaskOption[] = [{ value: 'completed', label: 'Completed', status: 'completed' }];

export function OfficerCompletedScreen() {
  return (
    <TaskList
      title="Completed"
      options={OPTIONS}
      showOfficer={false}
      emptyMessage={() => 'Repairs you finish appear here.'}
    />
  );
}
