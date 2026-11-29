import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Eye, EyeOff, LockKeyhole, Mail, Shield, ShieldAlert } from "lucide-react";
import api from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function AdminLogin() {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [isStudentDenied, setIsStudentDenied] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();

    setError("");
    setIsStudentDenied(false);
    setLoading(true);

    try {
      // 1. Authenticate credentials
      const response = await api.post("/auth/login", {
        email: email.trim().toLowerCase(),
        password,
      });

      const token = response.data.access_token || response.data.token;
      if (!token) {
        throw new Error("No authentication token received.");
      }

      // 2. Authoritatively verify user role from backend before establishing admin session
      const userProfile = await api.get("/users/me", {
        headers: { Authorization: `Bearer ${token}` },
      });

      const role = userProfile.data?.role;
      if (role !== "admin" && role !== "administrator") {
        // Explicitly reject students trying to sign in to Admin Portal
        setIsStudentDenied(true);
        setError(
          "Access Denied: This account holds the 'student' role. Only authorized administrators can access the Admin Portal."
        );
        return;
      }

      // 3. Authorized admin: establish session and navigate to Admin Console
      await login(token);
      navigate("/admin");
    } catch (err) {
      const message =
        err.response?.data?.detail ||
        "Unable to sign in. Please verify your administrative credentials.";
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0f172a] text-white">
      <div className="grid min-h-screen lg:grid-cols-2">
        {/* Left Branding / Security Panel */}
        <div className="relative hidden overflow-hidden bg-slate-950 p-12 lg:flex lg:flex-col lg:justify-between border-r border-slate-800">
          <div className="relative z-10">
            <Link
              to="/welcome"
              className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400 hover:text-white transition mb-10"
            >
              <ArrowLeft size={16} />
              <span>Back to Portal Selection</span>
            </Link>

            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-purple-600 text-white shadow-lg shadow-purple-600/30">
                <Shield size={22} />
              </div>
              <div>
                <span className="text-xl font-bold tracking-tight text-white">
                  Campus Connect
                </span>
                <span className="block text-[11px] font-semibold text-purple-400">
                  Institutional Governance
                </span>
              </div>
            </div>
          </div>

          <div className="relative z-10 max-w-lg my-auto py-12">
            <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-950/40 px-3.5 py-1 text-xs font-semibold text-purple-300 mb-6">
              <Shield size={13} />
              <span>Restricted Administrative Zone</span>
            </div>

            <h1 className="text-4xl font-extrabold leading-tight tracking-tight text-white sm:text-5xl">
              Control Center & Campus Governance
            </h1>

            <p className="mt-5 text-sm sm:text-base leading-relaxed text-slate-400">
              Authorized access point for institution administrators. Manage platform-wide announcements,
              oversee community moderation logs, publish academic resources, and govern student accounts.
            </p>

            <div className="mt-8 rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-3">
              <p className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
                Security & Compliance
              </p>
              <p className="text-xs text-slate-400 leading-relaxed">
                All administrative actions are transactionally audited with immutable timestamps.
                Student accounts attempting login here are rejected.
              </p>
            </div>
          </div>

          <div className="relative z-10 text-xs text-slate-500">
            Campus Connect · Thapar Institute of Engineering & Technology
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="flex items-center justify-center px-6 py-12 sm:px-10 bg-slate-900">
          <div className="w-full max-w-md">
            {/* Mobile Header */}
            <div className="mb-8 flex items-center justify-between lg:hidden">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-600 text-white">
                  <Shield size={18} />
                </div>
                <span className="font-bold text-white">Admin Portal</span>
              </div>
              <Link to="/welcome" className="text-xs text-slate-400 hover:text-white">
                Portals
              </Link>
            </div>

            <div className="mb-8">
              <div className="inline-block rounded-full bg-purple-500/10 border border-purple-500/20 px-3 py-1 text-xs font-bold text-purple-400 uppercase tracking-wider mb-2">
                Restricted Login
              </div>
              <h2 className="text-3xl font-extrabold tracking-tight text-white">
                Administrator Sign In
              </h2>
              <p className="mt-2 text-sm text-slate-400">
                Authenticate with verified administrator credentials.
              </p>
            </div>

            {error && (
              <div
                className={`mb-6 rounded-2xl border p-4 text-sm ${
                  isStudentDenied
                    ? "border-amber-500/30 bg-amber-950/40 text-amber-300"
                    : "border-red-500/30 bg-red-950/40 text-red-300"
                }`}
              >
                <div className="flex items-start gap-3">
                  <ShieldAlert size={18} className="flex-shrink-0 mt-0.5" />
                  <div className="space-y-2">
                    <p>{error}</p>
                    {isStudentDenied && (
                      <Link
                        to="/login"
                        className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-200 underline hover:text-white"
                      >
                        <span>Switch to Student Login</span>
                        <ArrowRight size={14} />
                      </Link>
                    )}
                  </div>
                </div>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-300">
                  Administrator Email
                </label>
                <div className="relative">
                  <Mail
                    size={18}
                    className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500"
                  />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="admin@thapar.edu"
                    required
                    className="h-12 w-full rounded-xl border border-slate-700 bg-slate-950 pl-11 pr-4 text-sm text-white outline-none transition placeholder:text-slate-500 focus:border-purple-500 focus:ring-4 focus:ring-purple-500/20"
                  />
                </div>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-300">
                  Password
                </label>
                <div className="relative">
                  <LockKeyhole
                    size={18}
                    className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500"
                  />
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••••••"
                    required
                    className="h-12 w-full rounded-xl border border-slate-700 bg-slate-950 pl-11 pr-11 text-sm text-white outline-none transition placeholder:text-slate-500 focus:border-purple-500 focus:ring-4 focus:ring-purple-500/20"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300"
                    aria-label="Toggle password visibility"
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-purple-600 px-5 py-3.5 text-sm font-semibold text-white shadow-lg shadow-purple-600/30 hover:bg-purple-500 disabled:opacity-60 transition"
              >
                {loading ? (
                  <span>Verifying credentials...</span>
                ) : (
                  <>
                    <span>Sign In to Admin Console</span>
                    <ArrowRight size={16} />
                  </>
                )}
              </button>
            </form>

            <div className="mt-8 border-t border-slate-800 pt-6 space-y-3 text-center text-xs text-slate-400">
              <p>
                Are you a student?{" "}
                <Link to="/login" className="font-semibold text-purple-400 hover:text-purple-300">
                  Go to Student Portal Sign In
                </Link>
              </p>
              <p>
                <Link to="/welcome" className="text-slate-500 hover:text-slate-300">
                  ← Back to Portal Selection
                </Link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
