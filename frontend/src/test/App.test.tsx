import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage } from "../pages/LoginPage";
import { StatusBadge } from "../components/UiPrimitives";

describe("M.A.R.C.8 Frontend UI", () => {
  it("renders the official M.A.R.C.8 logo and login form", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );
    const logo = screen.getByAltText(/M\.A\.R\.C\.8/i);
    expect(logo).toBeInTheDocument();
    expect(logo).toHaveAttribute("src", "/marc8-logo.png");
    expect(screen.getByRole("button", { name: /Sign In to M\.A\.R\.C\.8/i })).toBeInTheDocument();
  });

  it("switches between Sign In and Create Account tabs", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );
    fireEvent.click(screen.getByRole("button", { name: /Create Account/i }));
    expect(screen.getByPlaceholderText(/Alex Morgan/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Create Workspace Account/i })).toBeInTheDocument();
  });

  it("renders status badges cleanly for approval and sandbox states", () => {
    render(<StatusBadge status="pending_approval" />);
    expect(screen.getByText(/pending approval/i)).toBeInTheDocument();
  });
});
