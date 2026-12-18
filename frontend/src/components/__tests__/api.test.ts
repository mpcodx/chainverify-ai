import { describe, expect, it } from "vitest";
import { ApiError } from "@/services/api";

describe("Frontend API client & types", () => {
  it("constructs ApiError with status and code", () => {
    const err = new ApiError("Unauthorized", 401, "AUTH_ERROR");
    expect(err.status).toBe(401);
    expect(err.code).toBe("AUTH_ERROR");
    expect(err.message).toBe("Unauthorized");
  });
});
