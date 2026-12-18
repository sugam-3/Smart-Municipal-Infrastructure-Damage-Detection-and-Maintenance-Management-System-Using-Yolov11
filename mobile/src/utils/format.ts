const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const two = (n: number) => String(n).padStart(2, '0');

/** "17 Dec 2026, 08:13" in the phone's own time zone. */
export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}, ${two(d.getHours())}:${two(d.getMinutes())}`;
}

/** "17 Dec 2026" */
export function formatDate(iso: string): string {
  const d = new Date(iso);
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
}

/** A due date such as "2026-12-20" as a local date, without time-zone surprises. */
function parseDay(day: string): Date {
  const [y, m, d] = day.split('-').map(Number);
  return new Date(y, m - 1, d);
}

export function formatDay(day: string): string {
  const d = parseDay(day);
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
}

/** Past its due date and still being worked on. */
export function isOverdue(task: { due_date: string | null; status: string }): boolean {
  if (!task.due_date || (task.status !== 'assigned' && task.status !== 'in_progress')) return false;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return parseDay(task.due_date) < today;
}

/** Today as YYYY-MM-DD in the phone's time zone. */
export function today(): string {
  const d = new Date();
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
}
