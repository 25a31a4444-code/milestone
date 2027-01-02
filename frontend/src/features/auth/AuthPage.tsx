import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, ShieldCheck, Sparkles, Lock, Mail, User } from "lucide-react";
import { useAuth } from "../../app/AuthContext";
import { apiRequest } from "../../lib/api";
import { MilestoneGlobe } from "../../components/globe/MilestoneGlobe";
import { BrandLogo, Badge } from "../../components/ui/Shared";
import { DEGREE_GROUPS, getAcademicYearOptions, getDegreeMeta } from "../../lib/degrees";

export function AuthPage() {
  const { login, loginDemo, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register" | "forgot">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [college, setCollege] = useState("");
  const [degree, setDegree] = useState("B.Tech");
  const [customDegree, setCustomDegree] = useState("");
  const [department, setDepartment] = useState("Computer Science");
  const [currentYear, setCurrentYear] = useState("3");
  const [targetRole, setTargetRole] = useState("Software Engineer");
  const [error, setError] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Silently wake the cloud backend while the user reads the sign-in page
  useEffect(() => {
    apiRequest("/health").catch(() => {});
  }, []);

  const activeDegreeValue = degree === "__other__" ? customDegree.trim() : degree;
  const academicYearOptions = getAcademicYearOptions(degree === "__other__" ? null : degree);
  const selectedDegreeMeta = getDegreeMeta(degree);

  const handleDegreeChange = (nextDegree: string) => {
    setDegree(nextDegree);
    const nextYears = getAcademicYearOptions(nextDegree === "__other__" ? null : nextDegree);
    const currentNum = Number(currentYear);
    if (!currentNum || currentNum > nextYears.length) {
      setCurrentYear(String(nextYears.length));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfoMsg(null);
    setSubmitting(true);
    try {
      if (mode === "forgot") {
        const res = await apiRequest<{ message: string }>("/auth/forgot-password", {
          method: "POST",
          body: JSON.stringify({ email }),
        });
        setInfoMsg(res.message);
        return;
      }
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          full_name: fullName,
          email,
          password,
          college: college || undefined,
          degree: activeDegreeValue || undefined,
          department: department || undefined,
          current_year: currentYear ? Number(currentYear) : undefined,
          target_role: targetRole || undefined,
        });
      }
      navigate("/");
    } catch (err: any) {
      setError(err?.message || "Authentication failed. Please check your details.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10">
      <div className="mx-auto grid w-full max-w-6xl items-center gap-8 lg:grid-cols-12">
        {/* Left: Hero + Live 3D Globe */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          className="hidden lg:flex lg:col-span-7 flex-col justify-center pr-4"
        >
          <BrandLogo />
          <div className="mt-5 flex flex-wrap gap-2">
            <Badge tone="cyan">
              <Sparkles className="h-3 w-3" /> AI Education-to-Employment Intelligence
            </Badge>
            <Badge tone="violet">
              <ShieldCheck className="h-3 w-3" /> Links to official sources
            </Badge>
          </div>
          <h1 className="mt-4 text-4xl font-extrabold leading-tight tracking-tight text-gradient">
            Navigate Every Step From Campus to Career.
          </h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-[#A7B0C5]">
            Analyse your skills with scikit-learn TF-IDF matching, uncover real gaps, discover internships,
            hackathons, scholarships &amp; research programs via links to official sources, and plan every milestone with personalized recommendations and career tracking.
          </p>
          <div className="mt-2">
            <MilestoneGlobe />
          </div>
        </motion.div>

        {/* Right: Auth Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="lg:col-span-5"
        >
          <div className="glass-card rounded-3xl p-7 sm:p-8">
            <div className="mb-6 lg:hidden">
              <BrandLogo />
            </div>

            <div className="mb-6 flex rounded-xl border border-white/10 bg-[#0B1222]/70 p-1">
              {(["login", "register"] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => {
                    setMode(tab);
                    setError(null);
                  }}
                  className={`flex-1 rounded-lg py-2 text-xs font-semibold transition ${
                    mode === tab
                      ? "bg-[#956BFF]/25 text-white border border-[#956BFF]/40"
                      : "text-[#A7B0C5] hover:text-white"
                  }`}
                >
                  {tab === "login" ? "Sign In" : "Create Student Account"}
                </button>
              ))}
            </div>

            <h2 className="text-xl font-bold text-[#F5F7FF]">
              {mode === "login"
                ? "Welcome back"
                : mode === "forgot"
                  ? "Reset your password"
                  : "Launch your MILESTONE profile"}
            </h2>
            <p className="mt-1 text-xs text-[#A7B0C5]">
              {mode === "login"
                ? "Sign in with your student credentials. Passwords are protected with Argon2."
                : mode === "forgot"
                  ? "Enter your account email to receive a single-use, expiring reset link."
                  : "Use at least 8 characters with uppercase, lowercase, number, and symbol."}
            </p>

            {error && (
              <div className="mt-4 rounded-xl border border-rose-500/35 bg-rose-500/12 px-3.5 py-2.5 text-xs text-rose-200">
                {error}
              </div>
            )}
            {infoMsg && (
              <div className="mt-4 rounded-xl border border-[#55D9ED]/35 bg-[#55D9ED]/12 px-3.5 py-2.5 text-xs text-[#BCEEF7]">
                {infoMsg}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
              {mode === "register" && (
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">Full Name</label>
                  <div className="relative">
                    <User className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#7B88A6]" />
                    <input
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Aarav Sharma"
                      className="input-dark pl-9"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">Email Address</label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#7B88A6]" />
                  <input
                    required
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@university.edu"
                    className="input-dark pl-9"
                  />
                </div>
              </div>

              {mode !== "forgot" && (
                <div>
                  <div className="mb-1 flex items-center justify-between">
                    <label className="block text-xs font-medium text-[#A7B0C5]">Password</label>
                    {mode === "login" && (
                      <button
                        type="button"
                        onClick={() => {
                          setMode("forgot");
                          setError(null);
                          setInfoMsg(null);
                        }}
                        className="text-[11px] font-medium text-[#55D9ED] hover:underline"
                      >
                        Forgot password?
                      </button>
                    )}
                  </div>
                  <div className="relative">
                    <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#7B88A6]" />
                    <input
                      required
                      type="password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder={mode === "register" ? "Min 8 chars, Aa1!" : "Enter password"}
                      className="input-dark pl-9"
                    />
                  </div>
                </div>
              )}

              {mode === "register" && (
                <div className="grid gap-3 sm:grid-cols-2 pt-1">
                  <div>
                    <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">College / University</label>
                    <input
                      value={college}
                      onChange={(e) => setCollege(e.target.value)}
                      placeholder="e.g., NIT Trichy"
                      className="input-dark"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">Degree</label>
                    <select
                      value={degree}
                      onChange={(e) => handleDegreeChange(e.target.value)}
                      className="input-dark"
                    >
                      {DEGREE_GROUPS.map((group) => (
                        <optgroup key={group.category} label={group.category} className="bg-[#0B1222] text-[#A7B0C5]">
                          {group.options.map((opt) => (
                            <option key={opt.value} value={opt.value} className="bg-[#0B1222] text-[#F5F7FF]">
                              {opt.label}
                            </option>
                          ))}
                        </optgroup>
                      ))}
                      <option value="__other__" className="bg-[#0B1222] text-[#F5F7FF]">
                        Other (Enter custom degree)
                      </option>
                    </select>
                  </div>
                  {degree === "__other__" && (
                    <div className="sm:col-span-2">
                      <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">Specify Your Degree</label>
                      <input
                        required
                        value={customDegree}
                        onChange={(e) => setCustomDegree(e.target.value)}
                        placeholder="e.g., B.F.Sc, B.Stat, Integrated M.Tech"
                        className="input-dark"
                      />
                    </div>
                  )}
                  <div>
                    <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">Department</label>
                    <input
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      placeholder="Computer Science"
                      className="input-dark"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">
                      Academic Year{" "}
                      {selectedDegreeMeta && (
                        <span className="text-[10px] text-[#55D9ED]">({selectedDegreeMeta.years}-yr program)</span>
                      )}
                    </label>
                    <select
                      value={currentYear}
                      onChange={(e) => setCurrentYear(e.target.value)}
                      className="input-dark"
                    >
                      {academicYearOptions.map((opt) => (
                        <option key={opt.value} value={opt.value} className="bg-[#0B1222] text-[#F5F7FF]">
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="sm:col-span-2">
                    <label className="mb-1 block text-xs font-medium text-[#A7B0C5]">Target Career Role</label>
                    <select
                      value={targetRole}
                      onChange={(e) => setTargetRole(e.target.value)}
                      className="input-dark"
                    >
                      {[
                        "Software Engineer",
                        "Frontend Developer",
                        "Backend Engineer",
                        "Full-Stack Developer",
                        "Data Analyst",
                        "Data Scientist",
                        "Machine Learning Engineer",
                        "AI / Applied LLM Engineer",
                        "Cloud & DevOps Engineer",
                        "Cybersecurity Analyst",
                        "Mobile App Developer",
                        "Technical Product Manager",
                      ].map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              )}

              <button type="submit" disabled={submitting} className="btn-primary w-full mt-2 py-3">
                {submitting
                  ? "Please wait…"
                  : mode === "login"
                    ? "Sign In to MILESTONE"
                    : mode === "forgot"
                      ? "Send Password Reset Link"
                      : "Create Account & Continue"}
                <ArrowRight className="h-4 w-4" />
              </button>
              {mode === "forgot" && (
                <button
                  type="button"
                  onClick={() => {
                    setMode("login");
                    setError(null);
                    setInfoMsg(null);
                  }}
                  className="btn-secondary w-full py-2 text-xs"
                >
                  Back to Sign In
                </button>
              )}
            </form>

            <div className="mt-4 pt-4 border-t border-white/10">
              <button
                type="button"
                disabled={submitting}
                onClick={async () => {
                  setError(null);
                  setSubmitting(true);
                  try {
                    await loginDemo();
                    navigate("/");
                  } catch (firstErr: any) {
                    // Retry once automatically in case Render free tier is waking up from sleep
                    try {
                      await new Promise((r) => setTimeout(r, 3500));
                      await loginDemo();
                      navigate("/");
                    } catch (err: any) {
                      setError(
                        err?.message ||
                          firstErr?.message ||
                          "Could not start demo session. Please wait a few seconds and try again."
                      );
                    }
                  } finally {
                    setSubmitting(false);
                  }
                }}
                className="btn-secondary w-full py-2.5 text-xs border-[#55D9ED]/35 text-[#7BE4F4] hover:bg-[#55D9ED]/12"
              >
                <Sparkles className="h-3.5 w-3.5" /> Try Demo Student Account (Instant Preview)
              </button>
              <p className="mt-1.5 text-center text-[10px] text-[#7B88A6]">
                Pre-loaded sample student profile for quick hackathon walkthroughs. ·{" "}
                <Link to="/privacy" className="text-[#A7B0C5] hover:text-[#55D9ED] hover:underline">
                  Privacy Policy
                </Link>
              </p>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
