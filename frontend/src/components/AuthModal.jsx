
import React, { useState } from "react";
import { X } from "lucide-react";
import { api, setStoredSession } from "../services/api";

export default function AuthModal({ open, onClose, onSuccess }) {
  const [authMode, setAuthMode] = useState("login");
  const [registrationStep, setRegistrationStep] = useState("details");

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  function switchMode(mode) {
    setAuthMode(mode);
    setRegistrationStep("details");
    setError("");
    setMessage("");
    setOtp("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);

    try {
      if (authMode === "login") {
        const tokenResp = await api.login({ email, password });

        setStoredSession(tokenResp);
        onSuccess({ email: tokenResp.email, role: tokenResp.role });
        onClose();
      } else if (registrationStep === "details") {
        await api.requestRegistrationOtp({
          email,
          full_name: fullName,
          password,
        });

        setRegistrationStep("otp");
        setMessage("OTP sent successfully! Check your email.");
      } else {
        const tokenResp = await api.verifyRegistrationOtp({
          email,
          otp,
        });

        setStoredSession(tokenResp);
        onSuccess({ email: tokenResp.email, role: tokenResp.role });
        onClose();
      }
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="relative w-full max-w-md rounded-2xl border border-white/10 bg-slate-900 p-7 text-white shadow-2xl">
        <button
          type="button"
          onClick={onClose}
          className="absolute right-5 top-5 text-slate-400 hover:text-white"
        >
          <X size={20} />
        </button>

        <h2 className="mb-2 text-2xl font-bold">Welcome to FinSight AI</h2>
        <p className="mb-6 text-sm text-slate-400">
          {authMode === "login"
            ? "Sign in to access your financial dashboard."
            : registrationStep === "details"
            ? "Create your FinSight AI account."
            : "Verify your email to complete registration."}
        </p>

        <div className="mb-6 flex rounded-lg bg-slate-800 p-1">
          <button
            type="button"
            onClick={() => switchMode("login")}
            className={`flex-1 rounded-md py-2 text-sm ${
              authMode === "login"
                ? "bg-blue-600 text-white"
                : "text-slate-400"
            }`}
          >
            Login
          </button>

          <button
            type="button"
            onClick={() => switchMode("register")}
            className={`flex-1 rounded-md py-2 text-sm ${
              authMode === "register"
                ? "bg-blue-600 text-white"
                : "text-slate-400"
            }`}
          >
            Register
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {authMode === "register" && registrationStep === "details" && (
            <div>
              <label className="mb-1 block text-sm text-slate-300">
                Full Name
              </label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                minLength={2}
                maxLength={120}
                placeholder="Enter your full name"
                className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 outline-none focus:border-blue-500"
              />
            </div>
          )}

          <div>
            <label className="mb-1 block text-sm text-slate-300">
              Email Address
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              placeholder="Enter your email"
              readOnly={authMode === "register" && registrationStep === "otp"}
              className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 outline-none focus:border-blue-500"
            />
          </div>

          {authMode === "register" && registrationStep === "otp" ? (
            <div>
              <label className="mb-1 block text-sm text-slate-300">
                Email OTP
              </label>
              <input
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))}
                required
                minLength={6}
                maxLength={6}
                pattern="[0-9]{6}"
                placeholder="Enter 6-digit OTP"
                className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 tracking-widest outline-none focus:border-blue-500"
              />
            </div>
          ) : (
            <div>
              <label className="mb-1 block text-sm text-slate-300">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={8}
                maxLength={128}
                placeholder="Enter your password"
                className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 outline-none focus:border-blue-500"
              />
            </div>
          )}

          {error && (
            <p className="rounded-lg bg-red-500/10 p-3 text-sm text-red-400">
              {error}
            </p>
          )}

          {message && (
            <p className="rounded-lg bg-green-500/10 p-3 text-sm text-green-400">
              {message}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-blue-600 py-3 font-semibold text-white transition hover:bg-blue-500 disabled:opacity-50"
          >
            {loading
              ? "Please wait..."
              : authMode === "login"
              ? "Login"
              : registrationStep === "details"
              ? "Send Verification OTP"
              : "Verify OTP & Create Account"}
          </button>

          {authMode === "register" && registrationStep === "otp" && (
            <button
              type="button"
              onClick={() => {
                setRegistrationStep("details");
                setOtp("");
                setMessage("");
                setError("");
              }}
              className="w-full text-sm text-slate-400 hover:text-white"
            >
              Go back and edit details
            </button>
          )}
        </form>
      </div>
    </div>
  );
}
