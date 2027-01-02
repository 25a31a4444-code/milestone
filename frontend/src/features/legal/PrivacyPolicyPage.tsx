import { Link } from "react-router-dom";
import { ShieldCheck, ArrowLeft } from "lucide-react";
import { BrandLogo, GlassCard } from "../../components/ui/Shared";

export function PrivacyPolicyPage() {
  return (
    <div className="min-h-screen bg-[#0B1222] px-4 py-10 text-[#E5E9F5]">
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <BrandLogo />
          <Link to="/" className="btn-secondary text-xs">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to MILESTONE
          </Link>
        </div>

        <GlassCard className="space-y-6 p-6 sm:p-8">
          <div className="space-y-2 border-b border-white/10 pb-4">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#55D9ED]">
              <ShieldCheck className="h-4 w-4" /> Privacy Policy
            </div>
            <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Your Data &amp; Privacy on MILESTONE</h1>
            <p className="text-xs text-[#A7B0C5]">Last updated: January 2027</p>
          </div>

          <section className="space-y-2 text-sm leading-relaxed text-[#D8DFEE]">
            <h2 className="text-base font-bold text-[#F5F7FF]">1. Information We Collect</h2>
            <p>
              When you register for MILESTONE, we store your name, email address, password hash (secured with Argon2 — we
              never store plain-text passwords), and the academic/career details you choose to enter: college, degree,
              department, academic year, CGPA, skills, projects, certificates, saved opportunities, personal deadlines,
              application tracker entries, learning progress, and assistant conversations.
            </p>
          </section>

          <section className="space-y-2 text-sm leading-relaxed text-[#D8DFEE]">
            <h2 className="text-base font-bold text-[#F5F7FF]">2. How We Use Your Data</h2>
            <ul className="list-disc space-y-1 pl-5 text-[#A7B0C5]">
              <li>Compute skill-gap analyses, career matches, and rule-based readiness scores.</li>
              <li>Check published eligibility criteria against your profile.</li>
              <li>Send in-app alerts and (when configured and enabled in your preferences) deadline reminder emails.</li>
              <li>Provide password reset and email verification using single-use, expiring, SHA-256-hashed tokens.</li>
            </ul>
          </section>

          <section className="space-y-2 text-sm leading-relaxed text-[#D8DFEE]">
            <h2 className="text-base font-bold text-[#F5F7FF]">3. Third-Party Services</h2>
            <p>
              When optional server features are configured by the administrator, your data may be processed by:
            </p>
            <ul className="list-disc space-y-1 pl-5 text-[#A7B0C5]">
              <li><strong className="text-[#F5F7FF]">LLM Provider</strong> (Gemini or OpenAI-compatible API) — only when you chat in the AI Assistant and an API key is configured.</li>
              <li><strong className="text-[#F5F7FF]">Email Provider</strong> (Resend or SMTP) — only for password resets, email verification, and opted-in deadline reminders.</li>
              <li><strong className="text-[#F5F7FF]">Public Opportunity Links &amp; Feeds</strong> — listings link directly to external official websites, which have their own privacy policies.</li>
            </ul>
          </section>

          <section className="space-y-2 text-sm leading-relaxed text-[#D8DFEE]">
            <h2 className="text-base font-bold text-[#F5F7FF]">4. Account &amp; Data Deletion</h2>
            <p>
              You can permanently delete your account at any time from your <Link to="/profile" className="text-[#55D9ED] hover:underline">Profile</Link> page.
              Deleting your account immediately removes your user record and cascades deletion across your profile, skills,
              projects, certificates, saved opportunities, tracker entries, learning progress, notifications, email logs,
              and conversations. (The shared demo walkthrough account cannot be deleted.)
            </p>
          </section>

          <section className="space-y-2 text-sm leading-relaxed text-[#D8DFEE]">
            <h2 className="text-base font-bold text-[#F5F7FF]">5. Demo Account Notice</h2>
            <p>
              The shared demo student account is intended strictly for public previews and hackathon walkthroughs. Do not
              enter personal or sensitive information inside the demo account.
            </p>
          </section>
        </GlassCard>
      </div>
    </div>
  );
}
