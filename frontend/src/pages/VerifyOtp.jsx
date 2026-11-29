import { ArrowRight, CheckCircle2, KeyRound, Mail, RefreshCw, ShieldCheck } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import api from "../api/client";

export default function VerifyOtp() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const initialEmail = searchParams.get("email") || "";
  const [email, setEmail] = useState(initialEmail);
  const [otpDigits, setOtpDigits] = useState(["", "", "", "", "", ""]);
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [infoMessage, setInfoMessage] = useState("");
  const [cooldown, setCooldown] = useState(60);
  const [isEditingEmail, setIsEditingEmail] = useState(!initialEmail);

  const inputRefs = useRef([]);

  // Countdown timer for resend cooldown
  useEffect(() => {
    if (cooldown <= 0) return;
    const interval = setInterval(() => {
      setCooldown((prev) => {
        if (prev <= 1) {
          clearInterval(interval);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(interval);
  }, [cooldown]);

  // Focus first input on mount
  useEffect(() => {
    if (inputRefs.current[0] && !isEditingEmail) {
      inputRefs.current[0].focus();
    }
  }, [isEditingEmail]);

  const handleDigitChange = (index, value) => {
    // Only accept numeric character
    const sanitized = value.replace(/\D/g, "");
    if (!sanitized) {
      const nextDigits = [...otpDigits];
      nextDigits[index] = "";
      setOtpDigits(nextDigits);
      return;
    }

    const char = sanitized[sanitized.length - 1];
    const nextDigits = [...otpDigits];
    nextDigits[index] = char;
    setOtpDigits(nextDigits);

    // Auto-advance focus to next input
    if (index < 5 && inputRefs.current[index + 1]) {
      inputRefs.current[index + 1].focus();
    }
  };

  const handleKeyDown = (index, event) => {
    if (event.key === "Backspace" && !otpDigits[index] && index > 0) {
      inputRefs.current[index - 1].focus();
    }
  };

  const handlePaste = (event) => {
    event.preventDefault();
    const pasted = event.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    if (!pasted) return;

    const nextDigits = [...otpDigits];
    for (let i = 0; i < 6; i++) {
      nextDigits[i] = pasted[i] || "";
    }
    setOtpDigits(nextDigits);

    const targetIndex = Math.min(pasted.length, 5);
    if (inputRefs.current[targetIndex]) {
      inputRefs.current[targetIndex].focus();
    }
  };

  const currentOtp = otpDigits.join("");

  const handleVerify = async (event) => {
    event?.preventDefault();
    setError("");
    setInfoMessage("");

    const normEmail = email.trim().toLowerCase();
    if (!normEmail) {
      setError("Please enter the email address you registered with.");
      return;
    }

    if (currentOtp.length !== 6) {
      setError("Please enter the complete 6-digit verification code.");
      return;
    }

    setLoading(true);

    try {
      const response = await api.post("/auth/verify-otp", {
        email: normEmail,
        otp: currentOtp,
      });

      setSuccess(response.data?.message || "Email verified successfully! You can now sign in.");

      // Automatically navigate to login after brief delay
      setTimeout(() => {
        navigate("/login", {
          state: { message: "Email verified successfully! Please sign in with your credentials." },
        });
      }, 2000);
    } catch (err) {
      const rawDetail = err.response?.data?.detail;
      const message =
        typeof rawDetail === "string"
          ? rawDetail
          : (rawDetail?.message || "Verification failed. Please check your code.");

      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    if (cooldown > 0 || resending) return;

    setError("");
    setSuccess("");
    setInfoMessage("");

    const normEmail = email.trim().toLowerCase();
    if (!normEmail) {
      setError("Please enter a valid email address first.");
      return;
    }

    setResending(true);

    try {
      const response = await api.post("/auth/resend-otp", {
        email: normEmail,
      });

      setInfoMessage(response.data?.message || "A new 6-digit verification code has been sent.");
      setCooldown(response.data?.cooldown_seconds || 60);
      setOtpDigits(["", "", "", "", "", ""]);
      if (inputRefs.current[0]) {
        inputRefs.current[0].focus();
      }
    } catch (err) {
      const rawDetail = err.response?.data?.detail;
      const message =
        typeof rawDetail === "string"
          ? rawDetail
          : (rawDetail?.message || "Unable to resend code. Please try again shortly.");

      setError(message);
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f7f8fc]">
      <div className="grid min-h-screen lg:grid-cols-2">
        {/* Left Visual / Brand Panel */}
        <div className="relative hidden overflow-hidden bg-slate-950 lg:flex">
          <div className="absolute inset-0">
            <div className="absolute -left-32 -top-32 h-96 w-96 rounded-full border border-white/10" />
            <div className="absolute right-[-180px] top-20 h-[500px] w-[500px] rounded-full border border-white/10" />
            <div className="absolute bottom-[-180px] left-20 h-[450px] w-[450px] rounded-full bg-white/[0.025]" />
          </div>

          <div className="relative z-10 flex w-full flex-col justify-between p-12 xl:p-16">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-slate-950 shadow-md">
                <span className="text-lg font-bold">C</span>
              </div>
              <span className="text-lg font-bold text-white">Campus Connect</span>
            </div>

            <div className="max-w-xl">
              <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3.5 py-1 text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-6">
                <ShieldCheck size={14} />
                Identity Protection
              </div>

              <h1 className="text-5xl font-bold leading-[1.08] tracking-tight text-white xl:text-6xl">
                Verify your institutional email.
              </h1>

              <p className="mt-6 max-w-lg text-base leading-7 text-slate-400">
                To keep our campus network secure and trusted, every student account must verify ownership
                of their official <span className="font-semibold text-slate-200">@thapar.edu</span> email address.
              </p>
            </div>

            <div className="border-t border-white/10 pt-6 text-sm text-slate-500">
              Campus Connect &bull; Thapar Institute of Engineering & Technology
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="flex items-center justify-center px-6 py-12 sm:px-10 lg:px-14">
          <div className="w-full max-w-md">
            <div className="mb-8 flex items-center justify-between">
              <Link
                to="/login"
                className="inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-slate-900 transition"
              >
                &larr; Back to Sign In
              </Link>
              <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700 uppercase tracking-wider">
                <KeyRound size={12} />
                Step 2 of 2
              </div>
            </div>

            <div className="mb-8">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-600 mb-4 shadow-sm">
                <ShieldCheck size={26} />
              </div>

              <h2 className="text-3xl font-bold tracking-tight text-slate-950">
                Enter verification code
              </h2>

              <p className="mt-2 text-sm leading-6 text-slate-500">
                We sent a 6-digit verification code to{" "}
                <span className="font-semibold text-slate-800 break-all">
                  {email || "your registered email"}
                </span>
                . The code expires in 10 minutes.
              </p>
            </div>

            {/* Error Message */}
            {error && (
              <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 animate-in fade-in">
                <div className="font-semibold mb-1">Verification Problem</div>
                <div>{error}</div>
              </div>
            )}

            {/* Success Message */}
            {success && (
              <div className="mb-6 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800 flex items-start gap-3">
                <CheckCircle2 size={20} className="text-emerald-600 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold">{success}</div>
                  <div className="text-xs text-emerald-600 mt-1">Redirecting to sign in page...</div>
                </div>
              </div>
            )}

            {/* Info Message (e.g. Resent) */}
            {infoMessage && (
              <div className="mb-6 rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm text-blue-800 flex items-start gap-2.5">
                <RefreshCw size={16} className="text-blue-600 shrink-0 mt-0.5" />
                <div>{infoMessage}</div>
              </div>
            )}

            {/* Optional Email Edit Row */}
            <div className="mb-6 rounded-xl border border-slate-200/80 bg-slate-50/80 p-3.5">
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-500 font-medium flex items-center gap-1.5">
                  <Mail size={13} />
                  Verifying Account
                </span>
                <button
                  type="button"
                  onClick={() => setIsEditingEmail(!isEditingEmail)}
                  className="font-semibold text-indigo-600 hover:text-indigo-800 hover:underline"
                >
                  {isEditingEmail ? "Save" : "Change Email"}
                </button>
              </div>
              {isEditingEmail && (
                <div className="mt-2.5">
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="student@thapar.edu"
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-800 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                  />
                </div>
              )}
            </div>

            {/* OTP Form */}
            <form onSubmit={handleVerify} className="space-y-6">
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-3 text-center">
                  6-Digit Verification Code
                </label>

                <div className="flex justify-between gap-2 sm:gap-3" onPaste={handlePaste}>
                  {otpDigits.map((digit, index) => (
                    <input
                      key={index}
                      ref={(el) => (inputRefs.current[index] = el)}
                      type="text"
                      inputMode="numeric"
                      pattern="[0-9]*"
                      maxLength={1}
                      value={digit}
                      onChange={(e) => handleDigitChange(index, e.target.value)}
                      onKeyDown={(e) => handleKeyDown(index, e)}
                      disabled={loading || !!success}
                      aria-label={`Digit ${index + 1}`}
                      className="h-14 w-12 sm:w-14 text-center font-mono text-2xl font-bold rounded-xl border border-slate-200 bg-white shadow-sm outline-none transition focus:border-indigo-600 focus:ring-4 focus:ring-indigo-100 disabled:bg-slate-100 disabled:text-slate-400"
                    />
                  ))}
                </div>
              </div>

              {/* Submit Button */}
              <button
                type="submit"
                disabled={loading || currentOtp.length !== 6 || !!success}
                className="group flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-slate-950 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800 focus:outline-none focus:ring-4 focus:ring-slate-200 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading ? (
                  <span>Verifying Code...</span>
                ) : (
                  <>
                    <span>Verify and Activate Account</span>
                    <ArrowRight size={16} className="transition group-hover:translate-x-0.5" />
                  </>
                )}
              </button>

              {/* Resend Action with Cooldown */}
              <div className="text-center pt-2">
                <div className="text-xs text-slate-500 mb-2">
                  Didn't receive the code? Check your spam folder or request a new one.
                </div>
                {cooldown > 0 ? (
                  <span className="text-xs font-semibold text-slate-400 inline-flex items-center gap-1.5">
                    <RefreshCw size={13} className="animate-spin text-slate-300" />
                    Resend code in {cooldown}s
                  </span>
                ) : (
                  <button
                    type="button"
                    onClick={handleResend}
                    disabled={resending || !!success}
                    className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 hover:underline inline-flex items-center gap-1 disabled:opacity-50"
                  >
                    <RefreshCw size={13} className={resending ? "animate-spin" : ""} />
                    {resending ? "Sending..." : "Resend 6-Digit Code"}
                  </button>
                )}
              </div>
            </form>

            {/* Footer / Alternate Options */}
            <div className="mt-8 border-t border-slate-200/80 pt-6 text-center text-sm text-slate-500">
              Already verified?{" "}
              <Link to="/login" className="font-semibold text-slate-950 hover:underline">
                Sign in to your account
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
