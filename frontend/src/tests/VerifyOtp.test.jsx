import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import api from "../api/client";
import VerifyOtp from "../pages/VerifyOtp";

// Mock API client
vi.mock("../api/client", () => ({
  default: {
    post: vi.fn(),
    get: vi.fn(),
  },
}));

describe("VerifyOtp Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders verification page with email parameter", () => {
    render(
      <MemoryRouter initialEntries={["/verify-otp?email=student@thapar.edu"]}>
        <VerifyOtp />
      </MemoryRouter>
    );

    expect(screen.getByText(/Enter verification code/i)).toBeInTheDocument();
    expect(screen.getByText(/student@thapar.edu/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Verify and Activate Account/i })).toBeInTheDocument();
  });

  it("handles 6-digit input entry and submission", async () => {
    api.post.mockResolvedValueOnce({
      data: {
        message: "Email verified successfully! You can now sign in.",
        cooldown_seconds: 0,
      },
    });

    render(
      <MemoryRouter initialEntries={["/verify-otp?email=student@thapar.edu"]}>
        <VerifyOtp />
      </MemoryRouter>
    );

    const digitInputs = screen.getAllByRole("textbox", { name: /Digit/i });
    expect(digitInputs).toHaveLength(6);

    // Enter digits 1 through 6
    ["1", "2", "3", "4", "5", "6"].forEach((d, idx) => {
      fireEvent.change(digitInputs[idx], { target: { value: d } });
    });

    const submitBtn = screen.getByRole("button", { name: /Verify and Activate Account/i });
    expect(submitBtn).not.toBeDisabled();

    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/auth/verify-otp", {
        email: "student@thapar.edu",
        otp: "123456",
      });
      expect(screen.getByText(/Email verified successfully/i)).toBeInTheDocument();
    });
  });

  it("displays server error message on invalid code", async () => {
    api.post.mockRejectedValueOnce({
      response: {
        data: { detail: "Invalid verification code. 4 attempts remaining." },
      },
    });

    render(
      <MemoryRouter initialEntries={["/verify-otp?email=student@thapar.edu"]}>
        <VerifyOtp />
      </MemoryRouter>
    );

    const digitInputs = screen.getAllByRole("textbox", { name: /Digit/i });
    ["9", "9", "9", "9", "9", "9"].forEach((d, idx) => {
      fireEvent.change(digitInputs[idx], { target: { value: d } });
    });

    const submitBtn = screen.getByRole("button", { name: /Verify and Activate Account/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/Invalid verification code. 4 attempts remaining./i)).toBeInTheDocument();
    });
  });

  it("handles paste event across all 6 digits", () => {
    render(
      <MemoryRouter initialEntries={["/verify-otp?email=student@thapar.edu"]}>
        <VerifyOtp />
      </MemoryRouter>
    );

    const digitInputs = screen.getAllByRole("textbox", { name: /Digit/i });
    fireEvent.paste(digitInputs[0], {
      clipboardData: {
        getData: () => "654321",
      },
    });

    expect(digitInputs[0].value).toBe("6");
    expect(digitInputs[1].value).toBe("5");
    expect(digitInputs[2].value).toBe("4");
    expect(digitInputs[3].value).toBe("3");
    expect(digitInputs[4].value).toBe("2");
    expect(digitInputs[5].value).toBe("1");
  });
});
