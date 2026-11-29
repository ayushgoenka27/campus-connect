import { useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  GraduationCap,
  Lock,
  MessageCircle,
  Megaphone,
  Shield,
  Sparkles,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Landing() {
  const { user, loading } = useAuth();
  const navigate = useNavigate();

  // If already authenticated, redirect to appropriate portal
  useEffect(() => {
    if (!loading && user) {
      if (user.role === "admin" || user.role === "administrator") {
        navigate("/admin", { replace: true });
      } else {
        navigate("/", { replace: true });
      }
    }
  }, [user, loading, navigate]);

  return (
    <div className="min-h-screen bg-[#f7f8fc] text-slate-900">
      {/* Top Navbar */}
      <header className="border-b border-slate-200/80 bg-white/80 backdrop-blur-md sticky top-0 z-50">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-950 text-white shadow-md shadow-slate-900/10">
              <span className="text-lg font-bold">C</span>
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight">Campus Connect</span>
              <span className="hidden sm:inline-block ml-2 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
                Thapar Institute
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="text-sm font-semibold text-slate-600 hover:text-slate-900 transition px-3 py-2 rounded-lg"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="text-sm font-semibold text-white bg-slate-950 hover:bg-slate-800 transition px-4 py-2 rounded-xl shadow-sm"
            >
              Register
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="mx-auto max-w-7xl px-6 pt-12 pb-20">
        <div className="text-center max-w-3xl mx-auto mb-14">
          <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1 text-xs font-semibold text-slate-600 shadow-sm mb-6">
            <Sparkles size={14} className="text-indigo-600" />
            <span>Unified Campus Communication & Academic Hub</span>
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl lg:text-6xl text-slate-950 leading-[1.12]">
            Welcome to <span className="text-indigo-600">Campus Connect</span>
          </h1>

          <p className="mt-5 text-base sm:text-lg text-slate-600 leading-relaxed max-w-2xl mx-auto">
            Select your entry portal to access student campus life, peer discussions, and academic resources,
            or sign in with authorized administrative credentials.
          </p>
        </div>

        {/* Portal Entry Options */}
        <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto mb-20">
          {/* Card 1: Student Portal */}
          <div className="group relative flex flex-col justify-between rounded-3xl border border-slate-200 bg-white p-8 sm:p-10 shadow-sm hover:shadow-xl transition-all duration-300 hover:border-indigo-200">
            <div>
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600 mb-6 group-hover:bg-indigo-600 group-hover:text-white transition-colors">
                <GraduationCap size={28} />
              </div>

              <div className="inline-block rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700 uppercase tracking-wider mb-3">
                Student Portal
              </div>

              <h2 className="text-2xl font-bold text-slate-950 mb-3">
                Students & Campus Members
              </h2>

              <p className="text-sm text-slate-600 leading-relaxed mb-6">
                Connect with peers, participate in community discussions, browse course materials,
                view verified announcements, and message fellow students.
              </p>

              <div className="space-y-2.5 mb-8">
                <div className="flex items-center gap-2.5 text-xs text-slate-600">
                  <div className="h-1.5 w-1.5 rounded-full bg-indigo-600" />
                  <span>Institutional registration with <strong>@thapar.edu</strong> email</span>
                </div>
                <div className="flex items-center gap-2.5 text-xs text-slate-600">
                  <div className="h-1.5 w-1.5 rounded-full bg-indigo-600" />
                  <span>Interactive community feed, comments & like system</span>
                </div>
                <div className="flex items-center gap-2.5 text-xs text-slate-600">
                  <div className="h-1.5 w-1.5 rounded-full bg-indigo-600" />
                  <span>Real-time direct messaging and event RSVP tracking</span>
                </div>
              </div>
            </div>

            <div className="space-y-3 pt-6 border-t border-slate-100">
              <Link
                to="/login"
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-slate-950 px-5 py-3.5 text-sm font-semibold text-white shadow-md shadow-slate-900/10 hover:bg-slate-800 transition"
              >
                <span>Student Sign In</span>
                <ArrowRight size={16} />
              </Link>
              <Link
                to="/register"
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition"
              >
                <span>Create Student Account</span>
              </Link>
            </div>
          </div>

          {/* Card 2: Admin Portal */}
          <div className="group relative flex flex-col justify-between rounded-3xl border border-slate-200 bg-white p-8 sm:p-10 shadow-sm hover:shadow-xl transition-all duration-300 hover:border-purple-200">
            <div>
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-purple-50 text-purple-600 mb-6 group-hover:bg-purple-600 group-hover:text-white transition-colors">
                <Shield size={28} />
              </div>

              <div className="inline-block rounded-full bg-purple-50 px-3 py-1 text-xs font-bold text-purple-700 uppercase tracking-wider mb-3">
                Admin Portal
              </div>

              <h2 className="text-2xl font-bold text-slate-950 mb-3">
                Institutional Administrators
              </h2>

              <p className="text-sm text-slate-600 leading-relaxed mb-6">
                Restricted administrative control center for publishing official notices, managing academic resources,
                reviewing moderation reports, and overseeing account governance.
              </p>

              <div className="space-y-2.5 mb-8">
                <div className="flex items-center gap-2.5 text-xs text-slate-600">
                  <div className="h-1.5 w-1.5 rounded-full bg-purple-600" />
                  <span>Secure administrative role verification on authentication</span>
                </div>
                <div className="flex items-center gap-2.5 text-xs text-slate-600">
                  <div className="h-1.5 w-1.5 rounded-full bg-purple-600" />
                  <span>Official announcement broadcast & moderation audit logs</span>
                </div>
                <div className="flex items-center gap-2.5 text-xs text-slate-600">
                  <div className="h-1.5 w-1.5 rounded-full bg-purple-600" />
                  <span>User account status management with safe last-admin guards</span>
                </div>
              </div>
            </div>

            <div className="space-y-3 pt-6 border-t border-slate-100">
              <Link
                to="/admin/login"
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-purple-600 px-5 py-3.5 text-sm font-semibold text-white shadow-md shadow-purple-600/20 hover:bg-purple-700 transition"
              >
                <Lock size={16} />
                <span>Administrator Sign In</span>
                <ArrowRight size={16} />
              </Link>
              <div className="rounded-xl bg-slate-50 border border-slate-200/60 p-3 text-center">
                <p className="text-[11px] text-slate-500 font-medium">
                  Public admin registration is disabled. Administrator accounts are provisioned via backend CLI.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Feature Highlights Grid */}
        <div className="border-t border-slate-200/80 pt-16">
          <div className="text-center mb-10">
            <h3 className="text-lg font-bold text-slate-900">Platform Capabilities</h3>
            <p className="text-xs text-slate-500 mt-1">Built strictly according to the institutional SRS specifications</p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <div className="h-9 w-9 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center mb-3">
                <Users size={18} />
              </div>
              <h4 className="text-sm font-bold text-slate-900 mb-1">Campus Community</h4>
              <p className="text-xs text-slate-500 leading-relaxed">
                Post updates, like content, comment on peer threads, and search topics in reverse-chronological order.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <div className="h-9 w-9 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center mb-3">
                <Megaphone size={18} />
              </div>
              <h4 className="text-sm font-bold text-slate-900 mb-1">Notices & Alerts</h4>
              <p className="text-xs text-slate-500 leading-relaxed">
                Official notices categorized by academic, urgent, and general priorities with instant broadcasts.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <div className="h-9 w-9 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-3">
                <BookOpen size={18} />
              </div>
              <h4 className="text-sm font-bold text-slate-900 mb-1">Academic Resources</h4>
              <p className="text-xs text-slate-500 leading-relaxed">
                Admin-uploaded study materials, course-tagged references, and structured campus schedule entries.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <div className="h-9 w-9 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-3">
                <MessageCircle size={18} />
              </div>
              <h4 className="text-sm font-bold text-slate-900 mb-1">Direct Messaging</h4>
              <p className="text-xs text-slate-500 leading-relaxed">
                Persistent direct conversations and real-time WebSocket notifications with delivery status indicators.
              </p>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-8 px-6 text-center text-xs text-slate-500">
        <p>Campus Connect · Thapar Institute of Engineering & Technology · Software Requirements Specification v1.0</p>
      </footer>
    </div>
  );
}
