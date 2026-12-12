// The tasks, kept in memory while the site runs.
export interface Task {
  id: number;
  title: string;
  done: boolean;
}

const tasks: Task[] = [];

export function open(title: string): Task {
  const task = { id: tasks.length + 1, title, done: false };
  tasks.push(task);
  return task;
}

export function finish(title: string): Task | undefined {
  const task = tasks.find((t) => t.title === title);
  if (task) task.done = true;
  return task;
}
