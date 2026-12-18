import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import i18n from "@/i18n";
import { useAuth } from "@/providers/AuthProvider";
import { useTheme, type Theme } from "@/providers/ThemeProvider";
import { api, setApiLocale } from "@/lib/api/client";

type Locale = "es" | "en";

interface PreferencesContextValue {
  locale: Locale;
  theme: Theme;
  setLocale: (locale: Locale) => Promise<void>;
  setTheme: (theme: Theme) => Promise<void>;
  isSynchronizing: boolean;
}

const PreferencesContext =
  createContext<PreferencesContextValue | null>(null);

function getInitialLocale(): Locale {
  const stored = localStorage.getItem("workflow-locale");

  return stored === "es" ? "es" : "en";
}

export function PreferencesProvider({
  children,
}: {
  children: ReactNode;
}) {
  const { user } = useAuth();
  const themeContext = useTheme();

  const [locale, setLocaleState] =
    useState<Locale>(getInitialLocale);

  const [isSynchronizing, setIsSynchronizing] = useState(false);

  // Apply the initial locale to both the translator and API client.
  useEffect(() => {
    setApiLocale(locale);
    void i18n.changeLanguage(locale);
  }, [locale]);

  // Load the persisted preferences after authentication.
  useEffect(() => {
    let active = true;

    async function loadPreferences() {
      if (!user) {
        return;
      }

      try {
        const response = await api.get(
          "/users/me/preferences",
        );

        if (!active) {
          return;
        }

        const savedLocale = response.data.locale;
        const savedTheme = response.data.theme;

        if (
          savedLocale === "es" ||
          savedLocale === "en"
        ) {
          localStorage.setItem(
            "workflow-locale",
            savedLocale,
          );

          setLocaleState(savedLocale);
        }

        if (
          savedTheme === "light" ||
          savedTheme === "dark" ||
          savedTheme === "system"
        ) {
          themeContext.setTheme(savedTheme);
        }
      } catch (error) {
        // Local preferences remain usable when synchronization fails.
        console.error(
          "Unable to load user preferences.",
          error,
        );
      }
    }

    void loadPreferences();

    return () => {
      active = false;
    };
  }, [user?.id, themeContext.setTheme]);

  const setLocale = useCallback(async (nextLocale: Locale) => {
    localStorage.setItem("workflow-locale", nextLocale);
    setLocaleState(nextLocale);

    if (!user) return;

    setIsSynchronizing(true);

    try {
      await api.patch("/users/me/preferences", {
        locale: nextLocale,
      });
    } catch (error) {
      console.error("Unable to synchronize locale.", error);
      // The local preference remains active.
    } finally {
      setIsSynchronizing(false);
    }
  }, [user]);

  const setTheme = useCallback(async (nextTheme: Theme) => {
    // Update the interface and local preference immediately.
    themeContext.setTheme(nextTheme);

    if (!user) {
      return;
    }

    setIsSynchronizing(true);

    try {
      await api.patch("/users/me/preferences", {
        theme: nextTheme,
      });
    } catch (error) {
      // Keep the local choice even if the backend is unavailable.
      console.error(
        "Unable to synchronize theme preference.",
        error,
      );
    } finally {
      setIsSynchronizing(false);
    }
  }, [user, themeContext.setTheme]);

  const value = useMemo(
    () => ({
      locale,
      theme: themeContext.theme,
      setLocale,
      setTheme,
      isSynchronizing,
    }),
    [
      locale,
      themeContext.theme,
      setLocale,
      setTheme,
      isSynchronizing,
    ],
  );

  return (
    <PreferencesContext.Provider value={value}>
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferences() {
  const context = useContext(PreferencesContext);

  if (!context) {
    throw new Error(
      "usePreferences must be used inside PreferencesProvider.",
    );
  }

  return context;
}