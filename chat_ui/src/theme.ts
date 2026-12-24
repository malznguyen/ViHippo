export type ThemeChoice = "light" | "dark" | "system";

const KEY = "vihippo-theme";

export function readTheme(): ThemeChoice {
  const value = localStorage.getItem(KEY);
  if (value === "light" || value === "dark" || value === "system") return value;
  return "system";
}

export function resolvedTheme(choice: ThemeChoice): "light" | "dark" {
  if (choice === "light" || choice === "dark") return choice;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function applyTheme(choice: ThemeChoice) {
  localStorage.setItem(KEY, choice);
  document.documentElement.setAttribute("data-theme", resolvedTheme(choice));
}
