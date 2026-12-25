export interface DegreeOption {
  value: string;
  label: string;
  category: string;
  years: number;
  yearLabels?: string[];
}

export const DEGREE_GROUPS: { category: string; options: DegreeOption[] }[] = [
  {
    category: "Engineering & Technology",
    options: [
      { value: "B.Tech", label: "B.Tech (Bachelor of Technology)", category: "Engineering & Technology", years: 4 },
      { value: "B.E.", label: "B.E. (Bachelor of Engineering)", category: "Engineering & Technology", years: 4 },
      { value: "M.Tech", label: "M.Tech (Master of Technology)", category: "Engineering & Technology", years: 2 },
      { value: "M.E.", label: "M.E. (Master of Engineering)", category: "Engineering & Technology", years: 2 },
      { value: "B.Tech + M.Tech (Integrated)", label: "Integrated B.Tech + M.Tech", category: "Engineering & Technology", years: 5 },
      { value: "Diploma in Engineering", label: "Diploma in Engineering / Polytechnic", category: "Engineering & Technology", years: 3 },
    ],
  },
  {
    category: "Science & Computing",
    options: [
      { value: "B.Sc", label: "B.Sc (Bachelor of Science)", category: "Science & Computing", years: 3 },
      { value: "B.Sc (Hons)", label: "B.Sc (Hons) (4-Year Honours)", category: "Science & Computing", years: 4 },
      { value: "BCA", label: "BCA (Bachelor of Computer Applications)", category: "Science & Computing", years: 3 },
      { value: "B.S.", label: "B.S. (Bachelor of Science — 4 Year)", category: "Science & Computing", years: 4 },
      { value: "M.Sc", label: "M.Sc (Master of Science)", category: "Science & Computing", years: 2 },
      { value: "MCA", label: "MCA (Master of Computer Applications)", category: "Science & Computing", years: 2 },
      { value: "Integrated M.Sc", label: "Integrated M.Sc", category: "Science & Computing", years: 5 },
    ],
  },
  {
    category: "Commerce, Business & Management",
    options: [
      { value: "B.Com", label: "B.Com (Bachelor of Commerce)", category: "Commerce, Business & Management", years: 3 },
      { value: "B.Com (Hons)", label: "B.Com (Hons) (4-Year Honours)", category: "Commerce, Business & Management", years: 4 },
      { value: "BBA", label: "BBA (Bachelor of Business Administration)", category: "Commerce, Business & Management", years: 3 },
      { value: "BMS", label: "BMS (Bachelor of Management Studies)", category: "Commerce, Business & Management", years: 3 },
      { value: "BBM", label: "BBM (Bachelor of Business Management)", category: "Commerce, Business & Management", years: 3 },
      { value: "M.Com", label: "M.Com (Master of Commerce)", category: "Commerce, Business & Management", years: 2 },
      { value: "MBA", label: "MBA (Master of Business Administration)", category: "Commerce, Business & Management", years: 2 },
      { value: "PGDM", label: "PGDM (Post Graduate Diploma in Management)", category: "Commerce, Business & Management", years: 2 },
      { value: "Integrated BBA + MBA", label: "Integrated BBA + MBA (IPM)", category: "Commerce, Business & Management", years: 5 },
    ],
  },
  {
    category: "Arts, Humanities, Design & Education",
    options: [
      { value: "B.A.", label: "B.A. (Bachelor of Arts)", category: "Arts, Humanities, Design & Education", years: 3 },
      { value: "B.A. (Hons)", label: "B.A. (Hons) (4-Year Honours)", category: "Arts, Humanities, Design & Education", years: 4 },
      { value: "BFA", label: "BFA (Bachelor of Fine Arts)", category: "Arts, Humanities, Design & Education", years: 4 },
      { value: "B.Des", label: "B.Des (Bachelor of Design)", category: "Arts, Humanities, Design & Education", years: 4 },
      { value: "B.J.M.C.", label: "B.J.M.C. (Journalism & Mass Comm.)", category: "Arts, Humanities, Design & Education", years: 3 },
      { value: "B.Ed", label: "B.Ed (Bachelor of Education)", category: "Arts, Humanities, Design & Education", years: 2 },
      { value: "M.A.", label: "M.A. (Master of Arts)", category: "Arts, Humanities, Design & Education", years: 2 },
      { value: "MFA", label: "MFA (Master of Fine Arts)", category: "Arts, Humanities, Design & Education", years: 2 },
      { value: "M.Des", label: "M.Des (Master of Design)", category: "Arts, Humanities, Design & Education", years: 2 },
      { value: "M.Ed", label: "M.Ed (Master of Education)", category: "Arts, Humanities, Design & Education", years: 2 },
    ],
  },
  {
    category: "Architecture & Planning",
    options: [
      { value: "B.Arch", label: "B.Arch (Bachelor of Architecture)", category: "Architecture & Planning", years: 5 },
      { value: "B.Plan", label: "B.Plan (Bachelor of Planning)", category: "Architecture & Planning", years: 4 },
      { value: "M.Arch", label: "M.Arch (Master of Architecture)", category: "Architecture & Planning", years: 2 },
      { value: "M.Plan", label: "M.Plan (Master of Planning)", category: "Architecture & Planning", years: 2 },
    ],
  },
  {
    category: "Law",
    options: [
      { value: "LL.B.", label: "LL.B. (Bachelor of Laws — 3 Year)", category: "Law", years: 3 },
      { value: "B.A. LL.B.", label: "B.A. LL.B. (Integrated)", category: "Law", years: 5 },
      { value: "BBA LL.B.", label: "BBA LL.B. (Integrated)", category: "Law", years: 5 },
      { value: "B.Com LL.B.", label: "B.Com LL.B. (Integrated)", category: "Law", years: 5 },
      { value: "B.Sc LL.B.", label: "B.Sc LL.B. (Integrated)", category: "Law", years: 5 },
      { value: "LL.M.", label: "LL.M. (Master of Laws)", category: "Law", years: 2 },
    ],
  },
  {
    category: "Medicine, Pharmacy & Health Sciences",
    options: [
      {
        value: "MBBS",
        label: "MBBS (Medicine & Surgery)",
        category: "Medicine, Pharmacy & Health Sciences",
        years: 6,
        yearLabels: ["Year 1", "Year 2", "Year 3", "Year 4", "Year 5 (Final)", "Year 6 (Internship)"],
      },
      {
        value: "BDS",
        label: "BDS (Dental Surgery)",
        category: "Medicine, Pharmacy & Health Sciences",
        years: 5,
        yearLabels: ["Year 1", "Year 2", "Year 3", "Year 4", "Year 5 (Internship)"],
      },
      { value: "BAMS", label: "BAMS (Ayurvedic Medicine)", category: "Medicine, Pharmacy & Health Sciences", years: 5 },
      { value: "BHMS", label: "BHMS (Homeopathic Medicine)", category: "Medicine, Pharmacy & Health Sciences", years: 5 },
      { value: "B.Pharm", label: "B.Pharm (Bachelor of Pharmacy)", category: "Medicine, Pharmacy & Health Sciences", years: 4 },
      {
        value: "Pharm.D",
        label: "Pharm.D (Doctor of Pharmacy)",
        category: "Medicine, Pharmacy & Health Sciences",
        years: 6,
        yearLabels: ["Year 1", "Year 2", "Year 3", "Year 4", "Year 5", "Year 6 (Internship)"],
      },
      { value: "B.Sc Nursing", label: "B.Sc Nursing", category: "Medicine, Pharmacy & Health Sciences", years: 4 },
      { value: "BPT", label: "BPT (Bachelor of Physiotherapy)", category: "Medicine, Pharmacy & Health Sciences", years: 4 },
      { value: "M.D. / M.S.", label: "M.D. / M.S. (Medical Postgraduate)", category: "Medicine, Pharmacy & Health Sciences", years: 3 },
      { value: "M.Pharm", label: "M.Pharm (Master of Pharmacy)", category: "Medicine, Pharmacy & Health Sciences", years: 2 },
      { value: "MPH", label: "MPH (Master of Public Health)", category: "Medicine, Pharmacy & Health Sciences", years: 2 },
    ],
  },
  {
    category: "Agriculture & Veterinary",
    options: [
      { value: "B.Sc Agriculture", label: "B.Sc Agriculture", category: "Agriculture & Veterinary", years: 4 },
      { value: "B.V.Sc & A.H.", label: "B.V.Sc & A.H. (Veterinary Science)", category: "Agriculture & Veterinary", years: 5 },
      { value: "M.Sc Agriculture", label: "M.Sc Agriculture", category: "Agriculture & Veterinary", years: 2 },
    ],
  },
  {
    category: "Vocational, Hospitality & Professional",
    options: [
      { value: "B.Voc", label: "B.Voc (Bachelor of Vocation)", category: "Vocational, Hospitality & Professional", years: 3 },
      { value: "BHM", label: "BHM (Hotel Management)", category: "Vocational, Hospitality & Professional", years: 4 },
      { value: "CA", label: "CA (Chartered Accountancy)", category: "Vocational, Hospitality & Professional", years: 4 },
      { value: "CS", label: "CS (Company Secretary)", category: "Vocational, Hospitality & Professional", years: 3 },
      { value: "CMA", label: "CMA (Cost & Management Accounting)", category: "Vocational, Hospitality & Professional", years: 3 },
    ],
  },
  {
    category: "Doctoral & Research",
    options: [
      { value: "Ph.D.", label: "Ph.D. (Doctor of Philosophy)", category: "Doctoral & Research", years: 5 },
      { value: "M.Phil", label: "M.Phil (Master of Philosophy)", category: "Doctoral & Research", years: 2 },
    ],
  },
];

export const ALL_DEGREES: DegreeOption[] = DEGREE_GROUPS.flatMap((g) => g.options);

export function getDegreeMeta(degreeValue: string | null | undefined): DegreeOption | undefined {
  if (!degreeValue) return undefined;
  const needle = degreeValue.trim().toLowerCase();
  return ALL_DEGREES.find((d) => d.value.toLowerCase() === needle || d.label.toLowerCase() === needle);
}

export function getAcademicYearOptions(degreeValue: string | null | undefined): { value: number; label: string }[] {
  const meta = getDegreeMeta(degreeValue);
  const totalYears = meta?.years ?? 6;
  return Array.from({ length: totalYears }, (_, idx) => {
    const yearNum = idx + 1;
    if (meta?.yearLabels && meta.yearLabels[idx]) {
      return { value: yearNum, label: meta.yearLabels[idx] };
    }
    const suffix = meta && yearNum === totalYears ? " (Final Year)" : "";
    return { value: yearNum, label: `Year ${yearNum}${suffix}` };
  });
}
