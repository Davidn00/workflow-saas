import { describe, expect, it } from "vitest";

import { render, screen } from "@testing-library/react";

import { LoadingState } from "./LoadingState";

import { I18nextProvider } from "react-i18next";
import i18n from "@/i18n";

describe("LoadingState", () => {
  it("renders an accessible loading status", () => {
    render(
      <I18nextProvider i18n={i18n}>
        <LoadingState />
      </I18nextProvider>,
    );

    expect(screen.getByRole("status")).toBeInTheDocument();
  });
});