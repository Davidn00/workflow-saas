import { describe, expect, it } from "vitest";

import type {
  CustomerType,
  CustomerInput,
} from "./index";

describe("Customer API contract", () => {
  it("uses the exact customer types accepted by the backend", () => {
    const company: CustomerType = "COMPANY";
    const person: CustomerType = "PERSON";

    expect(company).toBe("COMPANY");
    expect(person).toBe("PERSON");
  });

  it("allows creating a person customer", () => {
    const customer: CustomerInput = {
      name: "Test Person",
      customer_type: "PERSON",
      status: "ACTIVE",
    };

    expect(customer.customer_type).toBe("PERSON");
  });
});