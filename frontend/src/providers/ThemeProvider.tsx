import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

export type Theme = "light" | "dark" | "system";

interface ThemeContextValue {
  theme: Theme;
  effectiveTheme: "light" | "dark";
  setTheme: (theme: Theme) => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

function getSystemTheme(): "light" | "dark" {
  // Fall back to light if the browser does not support matchMedia.
  if (typeof window.matchMedia !== "function") {
    return "light";
  }

  return window.matchMedia(
    "(prefers-color-scheme: dark)",
  ).matches
    ? "dark"
    : "light";
}

function getInitialTheme(): Theme {
  const saved = localStorage.getItem("workflow-theme");

  if (saved === "light" || saved === "dark" || saved === "system") {
    return saved;
  }

  return "system";
}

export function ThemeProvider({
  children,
}: {
  children: ReactNode;
}) {
  const [theme, setThemeState] = useState<Theme>(getInitialTheme);

  const [systemTheme, setSystemTheme] = useState<"light" | "dark">(
    getSystemTheme,
  );

  const effectiveTheme =
    theme === "system" ? systemTheme : theme;

  // Apply the effective theme to the document root.
  useEffect(() => {
    const root = document.documentElement;

    root.classList.toggle("dark", effectiveTheme === "dark");
    root.dataset.theme = theme;
    root.style.colorScheme = effectiveTheme;
  }, [theme, effectiveTheme]);

  // Follow operating system changes only in system mode.
  useEffect(() => {
    if (typeof window.matchMedia !== "function") {
      return;
    }

    const media = window.matchMedia(
      "(prefers-color-scheme: dark)",
    );

    const updateTheme = () => {
      setSystemTheme(
        media.matches ? "dark" : "light",
      );
    };

    updateTheme();

    media.addEventListener("change", updateTheme);

    return () => {
      media.removeEventListener("change", updateTheme);
    };
  }, []);

  const setTheme = useCallback((nextTheme: Theme) => {
    localStorage.setItem("workflow-theme", nextTheme);
    setThemeState(nextTheme);
  }, []);

  const value = useMemo(
    () => ({
      theme,
      effectiveTheme,
      setTheme,
    }),
    [theme, effectiveTheme, setTheme],
  );

  return (
    <ThemeContext.Provider value={value}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const context = useContext(ThemeContext);

  if (!context) {
    throw new Error(
      "useTheme must be used inside ThemeProvider.",
    );
  }

  return context;
}