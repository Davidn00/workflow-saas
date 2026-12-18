import {
  describe,
  expect,
  it,
  vi,
} from "vitest";

import {
  render,
  screen,
  fireEvent,
} from "@testing-library/react";

import {
  MemoryRouter,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";

const preferencesMock = vi.hoisted(() => ({
  locale: "es" as "es" | "en",
  setLocale: vi.fn(),
}));

vi.mock("@/providers/PreferencesProvider", () => ({
  usePreferences: () => preferencesMock,
}));

vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string) => key,
  }),
}));

import { LanguageSwitcher } from "./LanguageSwitcher";

function CurrentRoute() {
  const location = useLocation();

  return (
    <div data-testid="current-route">
      {location.pathname}
      {location.search}
    </div>
  );
}

describe("LanguageSwitcher", () => {
  it("changes the language without changing the current route", () => {
    render(
      <MemoryRouter
        initialEntries={[
          "/crm/customers?page=2",
        ]}
      >
        <Routes>
          <Route
            path="*"
            element={
              <>
                <LanguageSwitcher />
                <CurrentRoute />
              </>
            }
          />
        </Routes>
      </MemoryRouter>,
    );

    expect(
      screen.getByTestId("current-route"),
    ).toHaveTextContent("/crm/customers?page=2");

    fireEvent.click(
      screen.getByRole("button"),
    );

    expect(
      preferencesMock.setLocale,
    ).toHaveBeenCalledWith("en");

    expect(
      screen.getByTestId("current-route"),
    ).toHaveTextContent("/crm/customers?page=2");
  });
});