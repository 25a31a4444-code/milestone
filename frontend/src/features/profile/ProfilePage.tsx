import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Trash2, Save, Award, FolderGit2, Wrench, Pencil, X, FileUp, Sparkles, ShieldAlert, MailCheck } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { useAuth } from "../../app/AuthContext";
import { Badge, GlassCard } from "../../components/ui/Shared";
import { DEGREE_GROUPS, getAcademicYearOptions, getDegreeMeta } from "../../lib/degrees";
import type { ProfileData } from "../../types";

const TARGET_ROLES = [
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
];

function parseList(raw: string): string[] {
  return raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export function ProfilePage() {
  const { user, refreshUser, logout } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deleteConfirmText, setDeleteConfirmText] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [verifyMsg, setVerifyMsg] = useState<string | null>(null);
  const [sendingVerify, setSendingVerify] = useState(false);

  // Editable profile fields
  const [form, setForm] = useState({
    full_name: "",
    college: "",
    university: "",
    degree: "",
    department: "",
    current_year: "",
    graduation_year: "",
    cgpa: "",
    cgpa_scale: "10",
    programming_languages: "",
    interests: "",
    career_goals: "",
    achievements: "",
    preferred_locations: "",
    internship_preferences: "",
    target_role: "Software Engineer",
    academic_progress_pct: "0",
    courses_completed: "0",
    hackathons_participated: "0",
  });

  // Add skill / project / certificate forms
  const [newSkill, setNewSkill] = useState("");
  const [newSkillLevel, setNewSkillLevel] = useState("intermediate");
  const [projForm, setProjForm] = useState({ title: "", description: "", tech_stack: "", repo_url: "" });
  const [editingProjId, setEditingProjId] = useState<number | null>(null);
  const [certForm, setCertForm] = useState({ title: "", issuer: "", skills_covered: "", credential_url: "" });
  const [editingCertId, setEditingCertId] = useState<number | null>(null);

  // Resume skill extractor state
  const [resumeText, setResumeText] = useState("");
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [extracted, setExtracted] = useState<{
    source: string;
    detected_skills: string[];
    new_skills: string[];
    existing_skills: string[];
  } | null>(null);
  const [selectedImport, setSelectedImport] = useState<string[]>([]);

  const load = async () => {
    const p = await apiRequest<ProfileData>("/profile");
    setProfile(p);
    setForm({
      full_name: p.full_name || "",
      college: p.college || "",
      university: p.university || "",
      degree: p.degree || "",
      department: p.department || "",
      current_year: p.current_year ? String(p.current_year) : "",
      graduation_year: p.graduation_year ? String(p.graduation_year) : "",
      cgpa: p.cgpa !== null && p.cgpa !== undefined ? String(p.cgpa) : "",
      cgpa_scale: String(p.cgpa_scale || 10),
      programming_languages: (p.programming_languages || []).join(", "),
      interests: (p.interests || []).join(", "),
      career_goals: p.career_goals || "",
      achievements: (p.achievements || []).join(", "),
      preferred_locations: (p.preferred_locations || []).join(", "),
      internship_preferences: (p.internship_preferences || []).join(", "),
      target_role: p.target_role || "Software Engineer",
      academic_progress_pct: String(p.academic_progress_pct || 0),
      courses_completed: String(p.courses_completed || 0),
      hackathons_participated: String(p.hackathons_participated || 0),
    });
  };

  useEffect(() => {
    load().catch((e) => setError(e?.message || "Failed to load profile."));
  }, []);

  const flash = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 3500);
  };

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await apiRequest("/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: form.full_name,
          college: form.college || null,
          university: form.university || null,
          degree: form.degree || null,
          department: form.department || null,
          current_year: form.current_year ? Number(form.current_year) : null,
          graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
          cgpa: form.cgpa ? Number(form.cgpa) : null,
          cgpa_scale: form.cgpa_scale ? Number(form.cgpa_scale) : 10,
          programming_languages: parseList(form.programming_languages),
          interests: parseList(form.interests),
          career_goals: form.career_goals,
          achievements: parseList(form.achievements),
          preferred_locations: parseList(form.preferred_locations),
          internship_preferences: parseList(form.internship_preferences),
          target_role: form.target_role,
          academic_progress_pct: Number(form.academic_progress_pct || 0),
          courses_completed: Number(form.courses_completed || 0),
          hackathons_participated: Number(form.hackathons_participated || 0),
        }),
      });
      await load();
      await refreshUser();
      flash("Profile saved & career recommendations recalculated.");
    } catch (err: any) {
      setError(err?.message || "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  const addSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkill.trim()) return;
    await apiRequest("/profile/skills", {
      method: "POST",
      body: JSON.stringify({ name: newSkill.trim(), proficiency: newSkillLevel }),
    });
    setNewSkill("");
    await load();
    flash("Skill added & recommendations updated.");
  };

  const removeSkill = async (id: number) => {
    await apiRequest(`/profile/skills/${id}`, { method: "DELETE" });
    await load();
  };

  const addProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projForm.title.trim()) return;
    const body = JSON.stringify({
      title: projForm.title,
      description: projForm.description,
      tech_stack: parseList(projForm.tech_stack),
      repo_url: projForm.repo_url || null,
      status: "completed",
    });
    if (editingProjId !== null) {
      await apiRequest(`/profile/projects/${editingProjId}`, { method: "PUT", body });
      flash("Project updated.");
    } else {
      await apiRequest("/profile/projects", { method: "POST", body });
      flash("Project saved.");
    }
    setEditingProjId(null);
    setProjForm({ title: "", description: "", tech_stack: "", repo_url: "" });
    await load();
  };

  const addCert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!certForm.title.trim() || !certForm.issuer.trim()) return;
    const body = JSON.stringify({
      title: certForm.title,
      issuer: certForm.issuer,
      skills_covered: parseList(certForm.skills_covered),
      credential_url: certForm.credential_url || null,
    });
    if (editingCertId !== null) {
      await apiRequest(`/profile/certificates/${editingCertId}`, { method: "PUT", body });
      flash("Certificate updated.");
    } else {
      await apiRequest("/profile/certificates", { method: "POST", body });
      flash("Certificate saved.");
    }
    setEditingCertId(null);
    setCertForm({ title: "", issuer: "", skills_covered: "", credential_url: "" });
    await load();
  };

  const extractResume = async (e: React.FormEvent) => {
    e.preventDefault();
    setExtracting(true);
    setError(null);
    try {
      const fd = new FormData();
      if (resumeFile) fd.append("file", resumeFile);
      if (resumeText.trim()) fd.append("text", resumeText.trim());
      const res = await apiRequest<{
        source: string;
        detected_skills: string[];
        new_skills: string[];
        existing_skills: string[];
      }>("/profile/resume/extract", { method: "POST", body: fd });
      setExtracted(res);
      setSelectedImport(res.new_skills);
      if (res.detected_skills.length === 0) {
        flash("No canonical skills matched — try adding more technical detail.");
      }
    } catch (err: any) {
      setError(err?.message || "Failed to extract skills from resume.");
    } finally {
      setExtracting(false);
    }
  };

  const importExtracted = async () => {
    if (selectedImport.length === 0) return;
    const res = await apiRequest<{ added_count: number; added_skills: string[] }>("/profile/resume/import", {
      method: "POST",
      body: JSON.stringify({ skills: selectedImport }),
    });
    setExtracted(null);
    setSelectedImport([]);
    setResumeFile(null);
    setResumeText("");
    await load();
    flash(`Imported ${res.added_count} skill(s) from resume & updated ML matches!`);
  };

  if (!profile) {
    return <div className="glass-card h-80 animate-pulse rounded-3xl" />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#F5F7FF]">Student Profile & Academics</h1>
        <p className="text-sm text-[#A7B0C5]">
          Updating your profile automatically recalculates ML career matches, eligibility checks, and roadmap steps.
        </p>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-400/35 bg-emerald-500/12 px-4 py-2.5 text-xs font-medium text-emerald-200">
          {notice}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-400/35 bg-rose-500/12 px-4 py-2.5 text-xs font-medium text-rose-200">
          {error}
        </div>
      )}

      <form onSubmit={saveProfile} className="glass-card rounded-2xl p-6 space-y-5">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-[#F5F7FF]">Academic & Career Details</h2>
          <button type="submit" disabled={saving} className="btn-primary">
            <Save className="h-4 w-4" /> {saving ? "Saving…" : "Save Profile"}
          </button>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Full Name</label>
            <input className="input-dark" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">College</label>
            <input className="input-dark" value={form.college} onChange={(e) => setForm({ ...form, college: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">University</label>
            <input className="input-dark" value={form.university} onChange={(e) => setForm({ ...form, university: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Degree</label>
            <select
              className="input-dark"
              value={getDegreeMeta(form.degree)?.value ?? (form.degree ? "__other__" : "")}
              onChange={(e) => {
                const next = e.target.value;
                if (next === "__other__") return;
                const nextYears = getAcademicYearOptions(next);
                const cur = Number(form.current_year);
                setForm({
                  ...form,
                  degree: next,
                  current_year: cur && cur <= nextYears.length ? form.current_year : String(nextYears.length),
                });
              }}
            >
              <option value="" className="bg-[#0B1222] text-[#A7B0C5]">
                Select degree…
              </option>
              {DEGREE_GROUPS.map((group) => (
                <optgroup key={group.category} label={group.category} className="bg-[#0B1222] text-[#A7B0C5]">
                  {group.options.map((opt) => (
                    <option key={opt.value} value={opt.value} className="bg-[#0B1222] text-[#F5F7FF]">
                      {opt.label}
                    </option>
                  ))}
                </optgroup>
              ))}
              {form.degree && !getDegreeMeta(form.degree) && (
                <option value="__other__" className="bg-[#0B1222] text-[#F5F7FF]">
                  {form.degree} (Custom)
                </option>
              )}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Department</label>
            <input className="input-dark" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} placeholder="Computer Science" />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Target Career Role</label>
            <select className="input-dark" value={form.target_role} onChange={(e) => setForm({ ...form, target_role: e.target.value })}>
              {TARGET_ROLES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">
              Current Year{" "}
              {getDegreeMeta(form.degree) && (
                <span className="text-[10px] text-[#55D9ED]">({getDegreeMeta(form.degree)!.years}-yr program)</span>
              )}
            </label>
            <select
              className="input-dark"
              value={form.current_year}
              onChange={(e) => setForm({ ...form, current_year: e.target.value })}
            >
              <option value="" className="bg-[#0B1222] text-[#A7B0C5]">
                Select year…
              </option>
              {getAcademicYearOptions(form.degree).map((opt) => (
                <option key={opt.value} value={opt.value} className="bg-[#0B1222] text-[#F5F7FF]">
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Graduation Year</label>
            <input type="number" min={2020} max={2036} className="input-dark" value={form.graduation_year} onChange={(e) => setForm({ ...form, graduation_year: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-xs text-[#A7B0C5]">CGPA</label>
              <input type="number" step="0.01" min={0} max={10} className="input-dark" value={form.cgpa} onChange={(e) => setForm({ ...form, cgpa: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs text-[#A7B0C5]">Scale</label>
              <select className="input-dark" value={form.cgpa_scale} onChange={(e) => setForm({ ...form, cgpa_scale: e.target.value })}>
                <option value="10">10.0</option>
                <option value="4">4.0</option>
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Academic Progress (%)</label>
            <input type="number" min={0} max={100} className="input-dark" value={form.academic_progress_pct} onChange={(e) => setForm({ ...form, academic_progress_pct: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Courses Completed</label>
            <input type="number" min={0} className="input-dark" value={form.courses_completed} onChange={(e) => setForm({ ...form, courses_completed: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Hackathons Participated</label>
            <input type="number" min={0} className="input-dark" value={form.hackathons_participated} onChange={(e) => setForm({ ...form, hackathons_participated: e.target.value })} />
          </div>
          <div className="md:col-span-3">
            <label className="mb-1 block text-xs text-[#A7B0C5]">Programming Languages (comma-separated)</label>
            <input className="input-dark" value={form.programming_languages} onChange={(e) => setForm({ ...form, programming_languages: e.target.value })} placeholder="Python, TypeScript, SQL, C++" />
          </div>
          <div className="md:col-span-3">
            <label className="mb-1 block text-xs text-[#A7B0C5]">Interests (comma-separated)</label>
            <input className="input-dark" value={form.interests} onChange={(e) => setForm({ ...form, interests: e.target.value })} placeholder="machine learning, web development, cloud, open source" />
          </div>
          <div className="md:col-span-2">
            <label className="mb-1 block text-xs text-[#A7B0C5]">Preferred Work Locations</label>
            <input className="input-dark" value={form.preferred_locations} onChange={(e) => setForm({ ...form, preferred_locations: e.target.value })} placeholder="Bengaluru, Remote, London" />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#A7B0C5]">Internship Preferences</label>
            <input className="input-dark" value={form.internship_preferences} onChange={(e) => setForm({ ...form, internship_preferences: e.target.value })} placeholder="Remote, Paid, Research" />
          </div>
          <div className="md:col-span-3">
            <label className="mb-1 block text-xs text-[#A7B0C5]">Achievements (comma-separated)</label>
            <input className="input-dark" value={form.achievements} onChange={(e) => setForm({ ...form, achievements: e.target.value })} placeholder="Dean's List, Hackathon Finalist" />
          </div>
          <div className="md:col-span-3">
            <label className="mb-1 block text-xs text-[#A7B0C5]">Career Goals</label>
            <textarea rows={2} className="input-dark" value={form.career_goals} onChange={(e) => setForm({ ...form, career_goals: e.target.value })} placeholder="Describe what roles, impact, or industries you are targeting." />
          </div>
        </div>
      </form>

      {/* Resume / CV Skill Extractor */}
      <GlassCard className="border-[#55D9ED]/25">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
              <FileUp className="h-4 w-4 text-[#55D9ED]" /> Resume / CV Skill Extractor
            </h2>
            <p className="text-xs text-[#A7B0C5]">
              Upload a PDF/TXT resume or paste text — MILESTONE detects canonical skills and refreshes your ML matches instantly.
            </p>
          </div>
          <Badge tone="cyan">
            <Sparkles className="h-3 w-3" /> Instant Skill Sync
          </Badge>
        </div>

        <form onSubmit={extractResume} className="space-y-3">
          <div className="flex flex-wrap items-center gap-3">
            <label className="btn-secondary cursor-pointer text-xs">
              <FileUp className="h-3.5 w-3.5" />
              {resumeFile ? resumeFile.name : "Choose .pdf / .txt / .md"}
              <input
                type="file"
                accept=".pdf,.txt,.md"
                className="hidden"
                onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
              />
            </label>
            {resumeFile && (
              <button
                type="button"
                onClick={() => setResumeFile(null)}
                className="text-xs text-[#A7B0C5] hover:text-rose-200"
              >
                Clear file
              </button>
            )}
          </div>
          <textarea
            rows={3}
            className="input-dark text-xs"
            placeholder="…or paste your resume / skills summary here (e.g., Built REST APIs with Python, FastAPI, Docker, PostgreSQL, React, TypeScript, and Scikit-learn…)"
            value={resumeText}
            onChange={(e) => setResumeText(e.target.value)}
          />
          <button
            type="submit"
            disabled={extracting || (!resumeFile && resumeText.trim().length < 10)}
            className="btn-primary text-xs"
          >
            <Sparkles className="h-3.5 w-3.5" /> {extracting ? "Scanning Resume…" : "Extract Skills"}
          </button>
        </form>

        {extracted && (
          <div className="mt-4 space-y-3 rounded-2xl border border-white/10 bg-[#0B1222]/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-semibold text-[#F5F7FF]">
                Detected {extracted.detected_skills.length} skill(s) from <span className="text-[#55D9ED]">{extracted.source}</span>
              </span>
              <span className="text-[11px] text-[#A7B0C5]">Click pills to toggle import</span>
            </div>

            {extracted.new_skills.length > 0 && (
              <div>
                <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
                  New Skills ({extracted.new_skills.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {extracted.new_skills.map((sk) => {
                    const active = selectedImport.includes(sk);
                    return (
                      <button
                        key={sk}
                        type="button"
                        onClick={() =>
                          setSelectedImport((prev) =>
                            prev.includes(sk) ? prev.filter((x) => x !== sk) : [...prev, sk]
                          )
                        }
                        className={`rounded-full border px-3 py-1 text-[11px] font-medium transition ${
                          active
                            ? "border-[#55D9ED]/60 bg-[#55D9ED]/20 text-white"
                            : "border-white/12 bg-white/5 text-[#A7B0C5]"
                        }`}
                      >
                        {active ? "✓ " : "+ "}
                        {sk}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {extracted.existing_skills.length > 0 && (
              <div>
                <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-[#A7B0C5]">
                  Already in Profile ({extracted.existing_skills.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {extracted.existing_skills.map((sk) => (
                    <Badge key={sk} tone="slate">{sk}</Badge>
                  ))}
                </div>
              </div>
            )}

            {selectedImport.length > 0 && (
              <button type="button" onClick={importExtracted} className="btn-primary text-xs">
                <Plus className="h-3.5 w-3.5" /> Import {selectedImport.length} Selected Skill(s)
              </button>
            )}
          </div>
        )}
      </GlassCard>

      {/* Technical Skills */}
      <GlassCard>
        <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
          <Wrench className="h-4 w-4 text-[#55D9ED]" /> Technical Skills
        </h2>
        <form onSubmit={addSkill} className="mb-4 flex flex-wrap gap-2">
          <input
            className="input-dark flex-1 min-w-[180px]"
            placeholder="Add skill (e.g., React, Docker, Pandas, SQL)"
            value={newSkill}
            onChange={(e) => setNewSkill(e.target.value)}
          />
          <select className="input-dark w-36" value={newSkillLevel} onChange={(e) => setNewSkillLevel(e.target.value)}>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <button type="submit" className="btn-primary">
            <Plus className="h-4 w-4" /> Add Skill
          </button>
        </form>
        <div className="flex flex-wrap gap-2">
          {profile.skill_items.length === 0 ? (
            <p className="text-xs text-[#A7B0C5]">No skills added yet. Add skills to unlock accurate TF-IDF matching.</p>
          ) : (
            profile.skill_items.map((sk) => (
              <Badge key={sk.id} tone="cyan" className="py-1 pr-1.5 text-xs">
                {sk.name} <span className="text-[10px] opacity-75">({sk.proficiency})</span>
                <button
                  type="button"
                  onClick={() => removeSkill(sk.id)}
                  className="ml-1 rounded-full p-0.5 hover:bg-white/15"
                  aria-label={`Remove ${sk.name}`}
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </Badge>
            ))
          )}
        </div>
      </GlassCard>

      {/* Projects & Certificates */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
            <FolderGit2 className="h-4 w-4 text-[#B9A0FF]" /> Projects ({profile.projects.length})
          </h2>
          <form onSubmit={addProject} className="mb-4 space-y-2.5">
            <input required className="input-dark" placeholder="Project title" value={projForm.title} onChange={(e) => setProjForm({ ...projForm, title: e.target.value })} />
            <input className="input-dark" placeholder="Tech stack (comma-separated)" value={projForm.tech_stack} onChange={(e) => setProjForm({ ...projForm, tech_stack: e.target.value })} />
            <input className="input-dark" placeholder="Short description" value={projForm.description} onChange={(e) => setProjForm({ ...projForm, description: e.target.value })} />
            <div className="flex gap-2">
              <button type="submit" className="btn-secondary flex-1">
                {editingProjId !== null ? <Save className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
                {editingProjId !== null ? "Update Project" : "Add Project"}
              </button>
              {editingProjId !== null && (
                <button
                  type="button"
                  onClick={() => {
                    setEditingProjId(null);
                    setProjForm({ title: "", description: "", tech_stack: "", repo_url: "" });
                  }}
                  className="btn-secondary px-3"
                  aria-label="Cancel project edit"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
          </form>
          <div className="space-y-2.5">
            {profile.projects.map((p) => (
              <div key={p.id} className="flex items-start justify-between gap-2 rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
                <div>
                  <div className="text-sm font-semibold text-[#F5F7FF]">{p.title}</div>
                  {p.description && <p className="mt-0.5 text-xs text-[#A7B0C5]">{p.description}</p>}
                  <div className="mt-2 flex flex-wrap gap-1">
                    {p.tech_stack.map((t) => (
                      <Badge key={t} tone="violet">{t}</Badge>
                    ))}
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      setEditingProjId(p.id);
                      setProjForm({
                        title: p.title,
                        description: p.description || "",
                        tech_stack: (p.tech_stack || []).join(", "),
                        repo_url: p.repo_url || "",
                      });
                    }}
                    className="text-[#7B88A6] hover:text-[#55D9ED]"
                    title="Edit project"
                    aria-label={`Edit ${p.title}`}
                  >
                    <Pencil className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await apiRequest(`/profile/projects/${p.id}`, { method: "DELETE" });
                      if (editingProjId === p.id) {
                        setEditingProjId(null);
                        setProjForm({ title: "", description: "", tech_stack: "", repo_url: "" });
                      }
                      await load();
                    }}
                    className="text-[#7B88A6] hover:text-rose-300"
                    title="Delete project"
                    aria-label={`Delete ${p.title}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
            <Award className="h-4 w-4 text-[#55D9ED]" /> Certifications ({profile.certificates.length})
          </h2>
          <form onSubmit={addCert} className="mb-4 space-y-2.5">
            <input required className="input-dark" placeholder="Certificate title" value={certForm.title} onChange={(e) => setCertForm({ ...certForm, title: e.target.value })} />
            <input required className="input-dark" placeholder="Issuer (e.g., Coursera, AWS, Kaggle)" value={certForm.issuer} onChange={(e) => setCertForm({ ...certForm, issuer: e.target.value })} />
            <input className="input-dark" placeholder="Skills covered (comma-separated)" value={certForm.skills_covered} onChange={(e) => setCertForm({ ...certForm, skills_covered: e.target.value })} />
            <div className="flex gap-2">
              <button type="submit" className="btn-secondary flex-1">
                {editingCertId !== null ? <Save className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
                {editingCertId !== null ? "Update Certificate" : "Add Certificate"}
              </button>
              {editingCertId !== null && (
                <button
                  type="button"
                  onClick={() => {
                    setEditingCertId(null);
                    setCertForm({ title: "", issuer: "", skills_covered: "", credential_url: "" });
                  }}
                  className="btn-secondary px-3"
                  aria-label="Cancel certificate edit"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
          </form>
          <div className="space-y-2.5">
            {profile.certificates.map((c) => (
              <div key={c.id} className="flex items-start justify-between gap-2 rounded-xl border border-white/10 bg-[#0B1222]/60 p-3">
                <div>
                  <div className="text-sm font-semibold text-[#F5F7FF]">{c.title}</div>
                  <div className="text-xs text-[#A7B0C5]">{c.issuer}</div>
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {c.skills_covered.map((s) => (
                      <Badge key={s} tone="cyan">{s}</Badge>
                    ))}
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      setEditingCertId(c.id);
                      setCertForm({
                        title: c.title,
                        issuer: c.issuer,
                        skills_covered: (c.skills_covered || []).join(", "),
                        credential_url: "",
                      });
                    }}
                    className="text-[#7B88A6] hover:text-[#55D9ED]"
                    title="Edit certificate"
                    aria-label={`Edit ${c.title}`}
                  >
                    <Pencil className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await apiRequest(`/profile/certificates/${c.id}`, { method: "DELETE" });
                      if (editingCertId === c.id) {
                        setEditingCertId(null);
                        setCertForm({ title: "", issuer: "", skills_covered: "", credential_url: "" });
                      }
                      await load();
                    }}
                    className="text-[#7B88A6] hover:text-rose-300"
                    title="Delete certificate"
                    aria-label={`Delete ${c.title}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Account Verification, Privacy & Deletion */}
      <GlassCard className="border-rose-500/20 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[#F5F7FF]">
              <MailCheck className="h-4 w-4 text-[#55D9ED]" /> Account Security &amp; Email Verification
            </h2>
            <p className="text-xs text-[#A7B0C5]">
              Signed in as <strong className="text-[#F5F7FF]">{user?.email}</strong> · Role:{" "}
              <span className="capitalize text-[#CBB8FF]">{user?.role || "student"}</span>
            </p>
          </div>
          <div className="flex items-center gap-2">
            {user?.email_verified ? (
              <Badge tone="green">Email Verified</Badge>
            ) : user?.is_demo ? (
              <Badge tone="amber">Demo Account</Badge>
            ) : (
              <button
                type="button"
                disabled={sendingVerify}
                onClick={async () => {
                  setSendingVerify(true);
                  setVerifyMsg(null);
                  try {
                    const res = await apiRequest<{ message: string }>("/auth/send-verification", {
                      method: "POST",
                    });
                    setVerifyMsg(res.message);
                  } catch (err: any) {
                    setVerifyMsg(err?.message || "Could not send verification email.");
                  } finally {
                    setSendingVerify(false);
                  }
                }}
                className="btn-secondary text-xs"
              >
                {sendingVerify ? "Sending…" : "Send Verification Email"}
              </button>
            )}
          </div>
        </div>

        {verifyMsg && (
          <div className="rounded-xl border border-[#55D9ED]/30 bg-[#55D9ED]/10 px-3.5 py-2 text-xs text-[#BCEEF7]">
            {verifyMsg}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-bold text-rose-200">
              <ShieldAlert className="h-4 w-4" /> Delete Account
            </h3>
            <p className="mt-0.5 text-xs text-[#A7B0C5]">
              {user?.is_demo
                ? "The shared demo student account cannot be deleted."
                : "Permanently deletes your profile, skills, projects, tracker, progress, notifications, and conversations."}
              {" · "}
              <Link to="/privacy" className="text-[#55D9ED] hover:underline">
                Read Privacy Policy
              </Link>
            </p>
          </div>
          <button
            type="button"
            disabled={Boolean(user?.is_demo)}
            onClick={() => {
              setDeleteConfirmText("");
              setShowDeleteModal(true);
            }}
            className="rounded-xl border border-rose-500/40 bg-rose-500/15 px-4 py-2 text-xs font-semibold text-rose-200 transition hover:bg-rose-500/25 disabled:cursor-not-allowed disabled:opacity-45"
          >
            Delete Account
          </button>
        </div>
      </GlassCard>

      {showDeleteModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          onClick={() => setShowDeleteModal(false)}
        >
          <div
            className="glass-card w-full max-w-md rounded-2xl border border-rose-500/40 p-6 space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-rose-200">Confirm Permanent Deletion</h3>
              <button
                type="button"
                onClick={() => setShowDeleteModal(false)}
                className="text-[#A7B0C5] hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="text-xs leading-relaxed text-[#D8DFEE]">
              This action cannot be undone. All of your MILESTONE data will be permanently deleted immediately. Type{" "}
              <strong className="font-mono text-rose-200">DELETE</strong> to confirm.
            </p>
            <input
              className="input-dark font-mono"
              placeholder="Type DELETE"
              value={deleteConfirmText}
              onChange={(e) => setDeleteConfirmText(e.target.value)}
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowDeleteModal(false)}
                className="btn-secondary text-xs"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleting || deleteConfirmText.trim().toUpperCase() !== "DELETE"}
                onClick={async () => {
                  setDeleting(true);
                  setError(null);
                  try {
                    await apiRequest("/auth/me", {
                      method: "DELETE",
                      body: JSON.stringify({ confirm: "DELETE" }),
                    });
                    await logout();
                    navigate("/auth");
                  } catch (err: any) {
                    setError(err?.message || "Failed to delete account.");
                    setShowDeleteModal(false);
                  } finally {
                    setDeleting(false);
                  }
                }}
                className="rounded-xl border border-rose-500/60 bg-rose-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-rose-500 disabled:cursor-not-allowed disabled:opacity-45"
              >
                {deleting ? "Deleting…" : "Permanently Delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
