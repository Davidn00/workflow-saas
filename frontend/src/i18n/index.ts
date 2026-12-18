/// <reference types="vite/client" />

import i18n from "i18next";

import { initReactI18next } from "react-i18next";

import LanguageDetector from "i18next-browser-languagedetector";

import { resources } from "./resources";

// Read the saved language before initializing React.
const storedLocale = localStorage.getItem("workflow-locale");

const initialLocale =
  storedLocale === "es" || storedLocale === "en"
    ? storedLocale
    : undefined;

const namespaces = [
  "common",
  "auth",
  "organizations",
  "dashboard",
  "crm",
  "tasks",
  "approvals",
  "admin",
] as const;

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources,

    fallbackLng: "en",

    supportedLngs: ["es", "en"],

    // Shared labels are resolved from common when absent
    // in a feature-specific namespace.
    fallbackNS: "common",

    defaultNS: "common",

    ns: [...namespaces],

    lng: initialLocale,

    detection: {
      order: [
        "localStorage",
        "navigator",
      ],

      lookupLocalStorage: "workflow-locale",

      caches: [
        "localStorage",
      ],
    },

    interpolation: {
      // React escapes rendered content automatically.
      escapeValue: false,
    },

    debug:
      import.meta.env.VITE_ENABLE_DEBUG === "true",

    saveMissing: import.meta.env.DEV,

    missingKeyHandler: (
      _languages,
      namespace,
      key,
    ) => {
      if (import.meta.env.DEV) {
        console.warn(
          `[i18n] Missing translation: ${namespace}:${key}`,
        );
      }
    },

    react: {
      useSuspense: false,
    },
  });

// Keep the document language synchronized with the interface.
i18n.on("languageChanged", (language) => {
  document.documentElement.lang =
    language.startsWith("es") ? "es" : "en";
});

export default i18n;