import { TaskList, type TaskOption } from './TaskList';

const OPTIONS: TaskOption[] = [
  { value: 'all', label: 'All' },
  { value: 'pending', label: 'Pending', status: 'pending' },
  { value: 'assigned', label: 'Assigned', status: 'assigned' },
  { value: 'in_progress', label: 'In progress', status: 'in_progress' },
  { value: 'completed', label: 'Completed', status: 'completed' },
  { value: 'cancelled', label: 'Cancelled', status: 'cancelled' },
];

const EMPTY: Record<string, string> = {
  all: 'To request repair work, review an inspection as "Repair needed", then choose Request maintenance on it.',
  pending: 'Every request has an officer.',
  assigned: 'No task is waiting for an officer to start.',
  in_progress: 'No repair is being worked on right now.',
  completed: 'No repair has been completed yet.',
  cancelled: 'No task has been cancelled.',
};

export function EngineerTasksScreen() {
  return <TaskList title="Tasks" options={OPTIONS} showOfficer emptyMessage={(o) => EMPTY[o.value]} />;
}
