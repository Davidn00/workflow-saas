import React from "react";
import ReactDOM from "react-dom/client";

// Import global Tailwind 4 and shadcn/ui styles.
import "@/index.css";

// Initialize translations before rendering React.
import "@/i18n";

import { AppProviders } from "@/app/providers/AppProviders";
import { AppRouter } from "@/app/router/AppRouter";

const rootElement = document.getElementById("root");

if (!rootElement) {
  throw new Error("Root element was not found.");
}

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <AppProviders>
      <AppRouter />
    </AppProviders>
  </React.StrictMode>,
);