import { describe, expect, it, beforeEach } from "vitest";

import {
  render,
  screen,
  fireEvent,
} from "@testing-library/react";

import {
  ThemeProvider,
  useTheme,
} from "./ThemeProvider";

function TestThemeComponent() {
  const { theme, setTheme, effectiveTheme } = useTheme();

  return (
    <div>
      <span data-testid="theme">{theme}</span>

      <span data-testid="effective">{effectiveTheme}</span>

      <button onClick={() => setTheme("dark")}>
        Set dark
      </button>

      <button onClick={() => setTheme("system")}>
        Set system
      </button>
    </div>
  );
}

describe("ThemeProvider", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.className = "";
  });

  it("uses the saved theme", () => {
    localStorage.setItem("workflow-theme", "dark");

    render(
      <ThemeProvider>
        <TestThemeComponent />
      </ThemeProvider>,
    );

    expect(screen.getByTestId("theme")).toHaveTextContent("dark");

    expect(document.documentElement).toHaveClass("dark");
  });

  it("persists a theme change", () => {
    render(
      <ThemeProvider>
        <TestThemeComponent />
      </ThemeProvider>,
    );

    fireEvent.click(screen.getByText("Set dark"));

    expect(localStorage.getItem("workflow-theme")).toBe("dark");
  });

  it("supports the system theme", () => {
    render(
      <ThemeProvider>
        <TestThemeComponent />
      </ThemeProvider>,
    );

    fireEvent.click(screen.getByText("Set system"));

    expect(screen.getByTestId("theme")).toHaveTextContent("system");
  });
});