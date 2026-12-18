(function () {
  "use strict";

  try {
    // Read the persisted preference before rendering the application.
    var storedTheme = localStorage.getItem("workflow-theme");

    var theme = ["light", "dark", "system"].includes(storedTheme)
      ? storedTheme
      : "system";

    // Resolve the effective theme.
    var prefersDark = window.matchMedia(
      "(prefers-color-scheme: dark)"
    ).matches;

    var effectiveTheme =
      theme === "system"
        ? prefersDark
          ? "dark"
          : "light"
        : theme;

    var root = document.documentElement;

    root.classList.toggle("dark", effectiveTheme === "dark");
    root.style.colorScheme = effectiveTheme;
    root.dataset.theme = theme;
  } catch (error) {
    // If localStorage is unavailable, use the browser's system preference.
    console.warn("Unable to initialize the saved theme.", error);
  }
})();