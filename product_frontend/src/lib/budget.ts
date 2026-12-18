// shortcut: room budgets live in this browser's localStorage; move to the project API when the backend stores budgets.
const key = (projectId: string) => `hongchan:budget:${projectId}`;

export function getBudget(projectId: string): number | null {
  if (typeof window === "undefined") return null;
  const value = Number(window.localStorage.getItem(key(projectId)));
  return Number.isFinite(value) && value > 0 ? value : null;
}

export function setBudget(projectId: string, value: number | null) {
  if (value && value > 0) window.localStorage.setItem(key(projectId), String(Math.round(value)));
  else window.localStorage.removeItem(key(projectId));
}

export const baht = (value: number) => `฿${value.toLocaleString("th-TH")}`;
