import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { MemoryRouter } from "react-router-dom";
import Landing from "../pages/Landing";
import AdminLogin from "../pages/AdminLogin";
import Register from "../pages/Register";
import api from "../api/client";

// Mock AuthContext
const mockLogin = vi.fn();
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    user: null,
    loading: false,
    login: mockLogin,
  }),
}));

// Mock API client
vi.mock("../api/client", () => ({
  default: {
    post: vi.fn(),
    get: vi.fn(),
  },
}));

describe("Phase C - Portal Separation & Authentication", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("Landing page renders both Student Portal and Admin Portal options", () => {
    render(
      <MemoryRouter>
        <Landing />
      </MemoryRouter>
    );

    expect(screen.getByText(/Student Portal/i)).toBeInTheDocument();
    expect(screen.getByText(/Students & Campus Members/i)).toBeInTheDocument();
    expect(screen.getByText(/Admin Portal/i)).toBeInTheDocument();
    expect(screen.getByText(/Institutional Administrators/i)).toBeInTheDocument();
    expect(screen.getByText(/Student Sign In/i)).toBeInTheDocument();
    expect(screen.getByText(/Administrator Sign In/i)).toBeInTheDocument();
  });

  it("AdminLogin rejects student role accounts with explicit error message", async () => {
    // Mock login returning token
    api.post.mockResolvedValueOnce({
      data: { access_token: "student_jwt_token" },
    });
    // Mock users/me returning student role
    api.get.mockResolvedValueOnce({
      data: { id: 10, role: "student", full_name: "John Student" },
    });

    render(
      <MemoryRouter>
        <AdminLogin />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText(/admin@thapar.edu/i), {
      target: { value: "student@thapar.edu" },
    });
    fireEvent.change(screen.getByPlaceholderText(/••••••••••••/i), {
      target: { value: "Password123!" },
    });

    fireEvent.click(screen.getByRole("button", { name: /Sign In to Admin Console/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/This account holds the 'student' role/i)
      ).toBeInTheDocument();
    });

    // Verify login() was NOT called in AuthContext
    expect(mockLogin).not.toHaveBeenCalled();
  });

  it("Register page rejects non-thapar email addresses on submit", async () => {
    render(
      <MemoryRouter>
        <Register />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText(/Your full name/i), {
      target: { value: "External User" },
    });
    fireEvent.change(screen.getByPlaceholderText(/Choose a username/i), {
      target: { value: "ext_user" },
    });
    fireEvent.change(screen.getByPlaceholderText(/student@thapar.edu/i), {
      target: { value: "user@gmail.com" },
    });
    fireEvent.change(screen.getByPlaceholderText(/Create a secure password/i), {
      target: { value: "Password123!" },
    });

    fireEvent.click(screen.getByRole("button", { name: /Create account/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Registration is restricted to official Thapar email addresses \(@thapar\.edu\)/i)
      ).toBeInTheDocument();
    });

    expect(api.post).not.toHaveBeenCalled();
  });
});
