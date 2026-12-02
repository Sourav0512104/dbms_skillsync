"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

type User = {
  user_id: number;
  full_name: string;
  email: string;
  availability_hours: number;
  experience_years: number;
};

type Role = {
  role_id: number;
  title: string;
  role_type: string;
  slots_total: number;
  slots_filled: number;
  min_experience: number;
  project_id: number;
  project_name: string;
  project_type: string;
  owner_id?: number;
  skills: string[];
  search_score?: number;
};

type RecommendedRole = Role & {
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
};

type Profile = {
  bio: string;
  resume_text: string;
  projects: string[];
  skills: string[];
  availability_hours: number;
  experience_years: number;
  profile_visible: boolean;
  user: User;
};

type Application = {
  application_id: number;
  status: string;
  applied_at: string;
  role_id: number;
  role_title: string;
  role_type: string;
  project_id: number;
  project_name: string;
  assessment?: {
    score: number;
    total: number;
    percentage: number;
    passed: boolean;
  } | null;
};

type Candidate = {
  user_id?: number;
  name: string;
  skills: string[];
  final_score: number;
  skill_overlap: number;
  experience_years: number;
  availability_hours: number;
  endorsement_count?: number;
};

type RoleDraft = {
  project_name: string;
  project_type: string;
  title: string;
  role_type: string;
  slots_total: number;
  min_experience: number;
  skills: string[];
};

type Analytics = {
  project_id: number;
  name: string;
  total_applications: number;
  accepted: number;
  pending: number;
  rejected: number;
};

type PlatformInsights = {
  skill_supply: { skill: string; count: number }[];
  skill_demand_gap: { skill: string; demand: number; supply: number }[];
  profile_completeness: { score_bucket: number | string; count: number }[];
  embedding_coverage: { total_profiles: number; with_embedding: number; coverage_pct: number };
  application_funnel: {
    total_applications: number;
    pending: number;
    accepted: number;
    rejected: number;
    withdrawn: number;
  };
};

type NotificationItem = {
  id: string;
  type: string;
  title: string;
  body: string;
  read: boolean;
  created_at: string;
};

type OwnedRole = Role & {
  status: string;
  total_applications: number;
  pending_applications: number;
  accepted_applications: number;
};

type RoleApplicant = {
  application_id: number;
  status: string;
  applied_at: string;
  user_id: number;
  full_name: string;
  experience_years: number;
  availability_hours: number;
  skills: string[];
  bio: string;
  endorsement_count: number;
  assessment?: {
    score: number;
    total: number;
    percentage: number;
    passed: boolean;
  } | null;
};

type AssessmentQuestion = {
  index: number;
  topic: string;
  question: string;
  options: string[];
};

type ActiveAssessment = {
  role: Role;
  questions: AssessmentQuestion[];
  answers: number[];
};

type MyProject = {
  project_id: number;
  name: string;
  project_type: string;
  status: string;
  owner_id: number;
  is_owner: boolean;
};

type TeamDetails = {
  project: {
    project_id: number;
    name: string;
    project_type: string;
    status: string;
    owner_id: number;
    owner_name: string;
  };
  context: {
    description?: string;
    required_technologies?: string[];
    tech_stack_notes?: string;
    team_culture?: string;
  } | null;
  members: {
    user_id: number;
    full_name: string;
    experience_years: number;
    availability_hours: number;
    role_title: string;
    role_type: string;
    skills: string[];
  }[];
  skill_coverage: Record<string, number>;
  milestones: {
    milestone_id: number;
    title: string;
    due_at: string;
    completed: boolean;
  }[];
  is_owner: boolean;
};

type MessageThread = {
  thread_id: string;
  other_user_id: number;
  other_user_name: string;
  last_body: string;
  last_at: string;
  role_id: number | null;
  unread_count: number;
};

type MessageItem = {
  id: string;
  thread_id: string;
  sender_id: number;
  sender_name: string;
  recipient_id: number;
  body: string;
  created_at: string;
};

type AuditEntry = {
  id: string;
  action: string;
  changed_fields: string[];
  timestamp: string;
};

type ProfileSearchHit = {
  user_id: number;
  full_name: string;
  availability_hours: number;
  experience_years: number;
  bio: string;
  skills: string[];
  text_score: number;
};

type Section =
  | "overview"
  | "discover"
  | "my-roles"
  | "teams"
  | "messages"
  | "profile"
  | "applications"
  | "insights";

type ProfileDraft = Omit<Profile, "user"> & { full_name: string };

async function api<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
    cache: "no-store",
  });
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 401) {
      window.dispatchEvent(new CustomEvent("skillsync:session-expired"));
    }
    throw new Error(typeof result.detail === "string" ? result.detail : "Something went wrong.");
  }
  return result as T;
}

function initials(name: string) {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] ?? "")
    .join("")
    .toUpperCase();
}

function titleCase(value: string) {
  return value
    .split(/[_\s]+/)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

const navigation: { id: Section; label: string; symbol: string }[] = [
  { id: "overview", label: "Overview", symbol: "⌂" },
  { id: "discover", label: "Explore roles", symbol: "⌕" },
  { id: "my-roles", label: "My roles", symbol: "★" },
  { id: "teams", label: "Teams", symbol: "◈" },
  { id: "messages", label: "Messages", symbol: "✉" },
  { id: "profile", label: "My profile", symbol: "◉" },
  { id: "applications", label: "Applications", symbol: "▤" },
  { id: "insights", label: "Insights", symbol: "▥" },
];

const projectTypes = ["hackathon", "lab", "startup", "research", "competition"];
const roleTypes = [
  "frontend", "backend", "ml", "data", "devops", "design", "security", "research", "other",
];

export function Dashboard() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<ProfileDraft | null>(null);
  const [roles, setRoles] = useState<Role[]>([]);
  const [roleCatalog, setRoleCatalog] = useState<Role[]>([]);
  const [recommendations, setRecommendations] = useState<RecommendedRole[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [analytics, setAnalytics] = useState<Analytics[]>([]);
  const [platformInsights, setPlatformInsights] = useState<PlatformInsights | null>(null);

  const [notifs, setNotifs] = useState<NotificationItem[]>([]);
  const [unreadNotifs, setUnreadNotifs] = useState(0);
  const [unreadMsgs, setUnreadMsgs] = useState(0);
  const [showNotifs, setShowNotifs] = useState(false);

  const [ownedRoles, setOwnedRoles] = useState<OwnedRole[]>([]);
  const [selectedOwnedRole, setSelectedOwnedRole] = useState<OwnedRole | null>(null);
  const [roleApplicants, setRoleApplicants] = useState<RoleApplicant[]>([]);
  const [showContextForm, setShowContextForm] = useState<number | null>(null);

  const [myProjects, setMyProjects] = useState<MyProject[]>([]);
  const [selectedTeam, setSelectedTeam] = useState<TeamDetails | null>(null);
  const [endorseTarget, setEndorseTarget] = useState<{ user_id: number; full_name: string } | null>(null);

  const [threads, setThreads] = useState<MessageThread[]>([]);
  const [activeThread, setActiveThread] = useState<MessageThread | null>(null);
  const [threadMessages, setThreadMessages] = useState<MessageItem[]>([]);
  const [messageDraft, setMessageDraft] = useState("");
  const [composeRecipient, setComposeRecipient] = useState<{
    user_id: number;
    name: string;
    role_id?: number;
  } | null>(null);

  const [auditHistory, setAuditHistory] = useState<AuditEntry[]>([]);
  const [peopleQuery, setPeopleQuery] = useState("");
  const [peopleHits, setPeopleHits] = useState<ProfileSearchHit[]>([]);
  const [peopleSuggestions, setPeopleSuggestions] = useState<ProfileSearchHit[]>([]);
  const [showPeopleSuggestions, setShowPeopleSuggestions] = useState(false);
  const [peopleSearched, setPeopleSearched] = useState(false);
  const [searchingPeople, setSearchingPeople] = useState(false);
  const [discoverTab, setDiscoverTab] = useState<"roles" | "people">("roles");
  const [roleOwnerFilter, setRoleOwnerFilter] = useState<"all" | "others" | "mine">("all");

  const [section, setSection] = useState<Section>("overview");
  const [query, setQuery] = useState("");
  const [searchActive, setSearchActive] = useState(false);
  const [semanticSuggestions, setSemanticSuggestions] = useState<Role[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [activeAssessment, setActiveAssessment] = useState<ActiveAssessment | null>(null);
  const [modalError, setModalError] = useState("");
  const [submittingApplication, setSubmittingApplication] = useState(false);
  const [activeRole, setActiveRole] = useState<number | null>(null);
  const [matches, setMatches] = useState<Candidate[]>([]);
  const [busyRole, setBusyRole] = useState<number | null>(null);
  const [busyProfile, setBusyProfile] = useState(false);
  const [postingRole, setPostingRole] = useState(false);
  const [searchingRoles, setSearchingRoles] = useState(false);
  const [showRoleForm, setShowRoleForm] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    const [
      currentUser,
      currentProfile,
      currentRoles,
      currentApplications,
      currentAnalytics,
      currentRecs,
      currentInsights,
      currentCounts,
      currentNotifs,
      currentOwnedRoles,
      currentProjects,
      currentThreads,
      currentHistory,
    ] = await Promise.all([
      api<User>("/api/auth/me"),
      api<Profile>("/api/profiles/me"),
      api<Role[]>("/api/roles"),
      api<Application[]>("/api/applications"),
      api<Analytics[]>("/api/analytics/project-summary"),
      api<RecommendedRole[]>("/api/recommendations/roles?top_k=4").catch(() => []),
      api<PlatformInsights>("/api/analytics/platform-insights").catch(() => null),
      api<{ unread_notifications: number; unread_messages: number }>("/api/notifications/unread-count").catch(() => ({
        unread_notifications: 0,
        unread_messages: 0,
      })),
      api<NotificationItem[]>("/api/notifications").catch(() => []),
      api<OwnedRole[]>("/api/roles/mine").catch(() => []),
      api<MyProject[]>("/api/projects/mine").catch(() => []),
      api<MessageThread[]>("/api/messages/threads").catch(() => []),
      api<AuditEntry[]>("/api/profiles/me/history").catch(() => []),
    ]);

    return {
      user: currentUser,
      profile: {
        full_name: currentProfile.user.full_name,
        bio: currentProfile.bio ?? "",
        resume_text: currentProfile.resume_text ?? "",
        projects: currentProfile.projects ?? [],
        skills: currentProfile.skills ?? [],
        availability_hours: currentProfile.user.availability_hours,
        experience_years: currentProfile.user.experience_years,
        profile_visible: currentProfile.profile_visible,
      },
      roles: currentRoles,
      applications: currentApplications,
      analytics: currentAnalytics,
      recommendations: currentRecs,
      platformInsights: currentInsights,
      unreadNotifs: currentCounts.unread_notifications,
      unreadMsgs: currentCounts.unread_messages,
      notifs: currentNotifs,
      ownedRoles: currentOwnedRoles,
      myProjects: currentProjects,
      threads: currentThreads,
      auditHistory: currentHistory,
    };
  }, []);

  const updateWorkspace = useCallback((data: Awaited<ReturnType<typeof loadData>>) => {
    setUser(data.user);
    setProfile(data.profile);
    setRoles(data.roles);
    setRoleCatalog(data.roles);
    setApplications(data.applications);
    setAnalytics(data.analytics);
    setRecommendations(data.recommendations);
    setPlatformInsights(data.platformInsights);
    setUnreadNotifs(data.unreadNotifs);
    setUnreadMsgs(data.unreadMsgs);
    setNotifs(data.notifs);
    setOwnedRoles(data.ownedRoles);
    setMyProjects(data.myProjects);
    setThreads(data.threads);
    setAuditHistory(data.auditHistory);
  }, []);

  useEffect(() => {
    const expireSession = () => router.replace("/login");
    window.addEventListener("skillsync:session-expired", expireSession);
    return () => window.removeEventListener("skillsync:session-expired", expireSession);
  }, [router]);

  useEffect(() => {
    let active = true;
    async function initialize() {
      try {
        const data = await loadData();
        if (active) updateWorkspace(data);
      } catch (cause) {
        if (active) {
          setError(cause instanceof Error ? cause.message : "Unable to load your workspace.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void initialize();
    return () => {
      active = false;
    };
  }, [loadData, updateWorkspace]);

  useEffect(() => {
    if (!notice) return;
    const timeout = window.setTimeout(() => setNotice(""), 3200);
    return () => window.clearTimeout(timeout);
  }, [notice]);

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) return;
    let cancelled = false;
    const timer = window.setTimeout(async () => {
      try {
        const hits = await api<Role[]>(`/api/roles?search=${encodeURIComponent(trimmed)}`);
        if (!cancelled) {
          setSemanticSuggestions(hits.slice(0, 5));
        }
      } catch {
        if (!cancelled) setSemanticSuggestions([]);
      }
    }, 300);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query]);

  const profileCompletion = useMemo(() => {
    if (!profile) return 0;
    const completed = [
      Boolean(profile.bio.trim()),
      Boolean(profile.resume_text.trim()),
      profile.skills.length > 0,
      profile.projects.length > 0,
      profile.experience_years > 0,
    ].filter(Boolean).length;
    return Math.round((completed / 5) * 100);
  }, [profile]);

  useEffect(() => {
    const trimmed = peopleQuery.trim();
    if (trimmed.length < 2) return;
    let cancelled = false;
    const timer = window.setTimeout(async () => {
      try {
        const hits = await api<ProfileSearchHit[]>(
          `/api/search/profiles?q=${encodeURIComponent(trimmed)}`,
        );
        if (!cancelled) {
          setPeopleSuggestions(hits.slice(0, 5));
        }
      } catch {
        if (!cancelled) setPeopleSuggestions([]);
      }
    }, 300);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [peopleQuery]);

  const userSkillsLower = useMemo(
    () => new Set((profile?.skills ?? []).map((s) => s.toLowerCase())),
    [profile?.skills],
  );

  const screenedRoles = useMemo(() => {
    if (!user) return roles;
    if (roleOwnerFilter === "mine") {
      return roles.filter((r) => r.owner_id === user.user_id);
    }
    if (roleOwnerFilter === "others") {
      return roles.filter((r) => r.owner_id !== user.user_id);
    }
    return roles;
  }, [roles, roleOwnerFilter, user]);

  async function searchRoles(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setShowSuggestions(false);
    setSearchingRoles(true);
    try {
      const trimmed = query.trim();
      const search = trimmed ? `?search=${encodeURIComponent(trimmed)}` : "";
      const results = await api<Role[]>(`/api/roles${search}`);
      results.sort((a, b) => (b.search_score ?? 0) - (a.search_score ?? 0));
      setRoles(results);
      setSearchActive(Boolean(trimmed));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Role search failed.");
    } finally {
      setSearchingRoles(false);
    }
  }

  async function clearRoleSearch() {
    setQuery("");
    setSearchActive(false);
    setSemanticSuggestions([]);
    setShowSuggestions(false);
    setRoles(roleCatalog);
  }

  async function searchPeople(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!peopleQuery.trim()) return;
    setError("");
    setShowPeopleSuggestions(false);
    setSearchingPeople(true);
    try {
      const hits = await api<ProfileSearchHit[]>(
        `/api/search/profiles?q=${encodeURIComponent(peopleQuery.trim())}`,
      );
      setPeopleHits(hits);
      setPeopleSearched(true);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "People search failed.");
    } finally {
      setSearchingPeople(false);
    }
  }

  async function postRole(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPostingRole(true);
    setError("");
    const formData = new FormData(event.currentTarget);
    const role: RoleDraft = {
      project_name: String(formData.get("project_name") ?? "").trim(),
      project_type: String(formData.get("project_type") ?? ""),
      title: String(formData.get("title") ?? "").trim(),
      role_type: String(formData.get("role_type") ?? ""),
      slots_total: Number(formData.get("slots_total")),
      min_experience: Number(formData.get("min_experience")),
      skills: String(formData.get("skills") ?? "")
        .split(",")
        .map((skill) => skill.trim())
        .filter(Boolean),
    };

    try {
      await api("/api/roles", { method: "POST", body: JSON.stringify(role) });
      setQuery("");
      setShowRoleForm(false);
      setNotice("Your role is live. Teammates can now discover and apply.");
      updateWorkspace(await loadData());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Your role could not be published.");
    } finally {
      setPostingRole(false);
    }
  }

  async function applyToRole(role: Role) {
    setError("");
    setModalError("");
    try {
      const data = await api<{ role_id: number; title: string; questions: AssessmentQuestion[] }>(
        `/api/roles/${role.role_id}/assessment`,
      );
      setActiveAssessment({
        role,
        questions: data.questions,
        answers: data.questions.map(() => -1),
      });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load role knowledge check.");
    }
  }

  async function submitApplicationWithAssessment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeAssessment) return;
    if (activeAssessment.answers.some((a) => a < 0)) {
      setModalError("Please select an answer for all 3 evaluation questions before submitting.");
      return;
    }
    setSubmittingApplication(true);
    setModalError("");
    setError("");
    try {
      const res = await api<{
        status: string;
        assessment?: { score: number; total: number; percentage: number } | null;
      }>("/api/applications", {
        method: "POST",
        body: JSON.stringify({
          role_id: activeAssessment.role.role_id,
          assessment_answers: activeAssessment.answers,
        }),
      });
      const scoreText = res.assessment
        ? ` Knowledge check: ${res.assessment.score}/${res.assessment.total} (${res.assessment.percentage}%).`
        : "";
      setNotice(`Application for ${activeAssessment.role.title} submitted.${scoreText}`);
      setActiveAssessment(null);
      updateWorkspace(await loadData());
    } catch (cause) {
      setModalError(cause instanceof Error ? cause.message : "Your application could not be submitted.");
    } finally {
      setSubmittingApplication(false);
    }
  }

  async function findMatches(role: Role) {
    setActiveRole(role.role_id);
    setBusyRole(role.role_id);
    setError("");
    try {
      const result = await api<{ matches: Candidate[] }>("/api/match", {
        method: "POST",
        body: JSON.stringify({ role_id: role.role_id, top_k: 5, candidate_pool: 50, rerank: true }),
      });
      setMatches(result.matches);
      setSection("discover");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "We could not find matches for this role.");
    } finally {
      setBusyRole(null);
    }
  }

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profile) return;
    setBusyProfile(true);
    setError("");
    const formData = new FormData(event.currentTarget);
    const update: ProfileDraft = {
      full_name: String(formData.get("full_name") ?? "").trim(),
      bio: String(formData.get("bio") ?? "").trim(),
      resume_text: String(formData.get("resume_text") ?? "").trim(),
      projects: String(formData.get("projects") ?? "")
        .split("\n")
        .map((project) => project.trim())
        .filter(Boolean),
      skills: String(formData.get("skills") ?? "")
        .split(",")
        .map((skill) => skill.trim())
        .filter(Boolean),
      availability_hours: Number(formData.get("availability_hours")),
      experience_years: Number(formData.get("experience_years")),
      profile_visible: formData.get("profile_visible") === "on",
    };

    try {
      await api("/api/profiles/me", { method: "PUT", body: JSON.stringify(update) });
      setNotice("Your profile has been updated.");
      updateWorkspace(await loadData());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Your profile could not be saved.");
    } finally {
      setBusyProfile(false);
    }
  }

  async function markAllNotifsRead() {
    await api("/api/notifications/read-all", { method: "PUT" });
    setNotifs((prev) => prev.map((n) => ({ ...n, read: true })));
    setUnreadNotifs(0);
  }

  async function openApplicants(role: OwnedRole) {
    setSelectedOwnedRole(role);
    setError("");
    try {
      const list = await api<RoleApplicant[]>(`/api/roles/${role.role_id}/applications`);
      setRoleApplicants(list);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load applicants.");
    }
  }

  async function handleApplicationDecision(applicationId: number, status: "accepted" | "rejected") {
    setError("");
    try {
      await api(`/api/applications/${applicationId}/status`, {
        method: "PUT",
        body: JSON.stringify({ status }),
      });
      setNotice(`Application ${status}.`);
      if (selectedOwnedRole) {
        await openApplicants(selectedOwnedRole);
      }
      updateWorkspace(await loadData());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not update application status.");
    }
  }

  async function saveProjectContext(event: FormEvent<HTMLFormElement>, projectId: number) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = {
      project_id: projectId,
      description: String(form.get("description") ?? "").trim(),
      team_culture: String(form.get("team_culture") ?? "").trim(),
      tech_stack_notes: String(form.get("tech_stack_notes") ?? "").trim(),
      required_technologies: String(form.get("required_technologies") ?? "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
    };
    try {
      await api(`/api/projects/${projectId}/context`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setShowContextForm(null);
      setNotice("Project context saved to MongoDB.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Failed to save project context.");
    }
  }

  async function openTeam(projectId: number) {
    setError("");
    try {
      const team = await api<TeamDetails>(`/api/projects/${projectId}/team`);
      setSelectedTeam(team);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load team workspace.");
    }
  }

  async function addMilestone(event: FormEvent<HTMLFormElement>, projectId: number) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const title = String(form.get("title") ?? "").trim();
    const dueDate = String(form.get("due_at") ?? "");
    try {
      await api(`/api/projects/${projectId}/milestones`, {
        method: "POST",
        body: JSON.stringify({ title, due_at: new Date(dueDate).toISOString() }),
      });
      event.currentTarget.reset();
      await openTeam(projectId);
      setNotice("Milestone added.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not add milestone.");
    }
  }

  async function toggleMilestone(milestoneId: number, completed: boolean, projectId: number) {
    await api(`/api/milestones/${milestoneId}`, {
      method: "PUT",
      body: JSON.stringify({ completed: !completed }),
    });
    await openTeam(projectId);
  }

  async function submitEndorsement(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!endorseTarget || !selectedTeam) return;
    const form = new FormData(event.currentTarget);
    try {
      await api("/api/endorsements", {
        method: "POST",
        body: JSON.stringify({
          endorsed_id: endorseTarget.user_id,
          project_id: selectedTeam.project.project_id,
          skill: String(form.get("skill") ?? "").trim(),
          comment: String(form.get("comment") ?? "").trim(),
        }),
      });
      setNotice(`Endorsed ${endorseTarget.full_name}!`);
      setEndorseTarget(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not submit endorsement.");
    }
  }

  async function openThread(thread: MessageThread) {
    setActiveThread(thread);
    setComposeRecipient(null);
    const msgs = await api<MessageItem[]>(`/api/messages/thread/${encodeURIComponent(thread.thread_id)}`);
    setThreadMessages(msgs);
    setThreads((prev) =>
      prev.map((t) => (t.thread_id === thread.thread_id ? { ...t, unread_count: 0 } : t)),
    );
  }

  function startDirectMessage(recipientId: number, recipientName: string, roleId?: number) {
    setComposeRecipient({ user_id: recipientId, name: recipientName, role_id: roleId });
    setActiveThread(null);
    setThreadMessages([]);
    setSection("messages");
  }

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!messageDraft.trim()) return;
    const recipientId = activeThread?.other_user_id ?? composeRecipient?.user_id;
    const roleId = activeThread?.role_id ?? composeRecipient?.role_id;
    if (!recipientId) return;

    try {
      const sent = await api<MessageItem>("/api/messages", {
        method: "POST",
        body: JSON.stringify({
          recipient_id: recipientId,
          role_id: roleId ?? null,
          body: messageDraft.trim(),
        }),
      });
      setMessageDraft("");
      const updatedThreads = await api<MessageThread[]>("/api/messages/threads");
      setThreads(updatedThreads);
      const matchedThread = updatedThreads.find((t) => t.thread_id === sent.thread_id);
      if (matchedThread) {
        await openThread(matchedThread);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Failed to send message.");
    }
  }

  async function signOut() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.replace("/");
    router.refresh();
  }

  if (loading) {
    return <main className="loading-page">Preparing your SkillSync workspace…</main>;
  }

  if (!user || !profile) {
    return (
      <main className="loading-page">
        <div>
          <div className="error-message">{error || "Your workspace could not be loaded."}</div>
          <p><Link href="/login">Return to sign in</Link></p>
        </div>
      </main>
    );
  }

  const pageTitles: Record<Section, string> = {
    overview: "Your workspace",
    discover: "Explore opportunities",
    "my-roles": "Manage your roles",
    teams: "Project teams",
    messages: "Direct messages",
    profile: "Your profile",
    applications: "Your applications",
    insights: "Platform insights",
  };
  const appliedRoleIds = new Set(applications.map((application) => application.role_id));
  const displayedRoles = section === "overview" ? roleCatalog.slice(0, 4) : screenedRoles;

  return (
    <main className="dashboard-shell">
      <aside className="sidebar">
        <Link className="wordmark" href="/">
          <span className="brand-mark">S</span>
          SkillSync
        </Link>
        <nav className="sidebar-nav" aria-label="Main navigation">
          <div className="side-label">Workspace</div>
          {navigation.map((item) => (
            <button
              aria-current={section === item.id ? "page" : undefined}
              aria-label={item.label}
              className={`side-link ${section === item.id ? "active" : ""}`}
              key={item.id}
              onClick={() => {
                setSection(item.id);
                setError("");
                if (item.id === "my-roles" || item.id === "applications" || item.id === "overview") {
                  void loadData().then(updateWorkspace).catch(() => {});
                }
              }}
              type="button"
            >
              <span className="side-symbol" aria-hidden="true">{item.symbol}</span>
              <span>{item.label}</span>
              {item.id === "messages" && unreadMsgs > 0 && (
                <span className="nav-badge">{unreadMsgs}</span>
              )}
            </button>
          ))}
        </nav>
        <button
          aria-label="Sign out"
          className="mobile-signout side-link"
          onClick={signOut}
          type="button"
        >
          <span className="side-symbol" aria-hidden="true">↪</span>
          <span>Sign out</span>
        </button>
        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <span className="avatar">{initials(user.full_name)}</span>
            <div>
              <strong>{user.full_name}</strong>
              <span>Member account</span>
            </div>
          </div>
          <button className="side-link" onClick={signOut} type="button">
            <span className="side-symbol" aria-hidden="true">↪</span>
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      <section className="dashboard-main">
        <header className="dashboard-header">
          <div>
            <h1>{pageTitles[section]}</h1>
            <p>A considered space to find your next great collaboration.</p>
          </div>
          <div className="header-actions">
            <div className="notif-wrapper">
              <button
                aria-label="Notifications"
                className="notif-trigger"
                onClick={() => {
                  const next = !showNotifs;
                  setShowNotifs(next);
                  if (next) {
                    void loadData().then(updateWorkspace).catch(() => {});
                  }
                }}
                type="button"
              >
                🔔
                {unreadNotifs > 0 && <span className="notif-dot">{unreadNotifs}</span>}
              </button>
              {showNotifs && (
                <div className="notif-popover">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <strong style={{ fontSize: 13 }}>Notifications</strong>
                    {unreadNotifs > 0 && (
                      <button
                        className="button quiet small"
                        onClick={markAllNotifsRead}
                        type="button"
                      >
                        Mark all read
                      </button>
                    )}
                  </div>
                  {notifs.length === 0 ? (
                    <p className="muted" style={{ fontSize: 12, marginTop: 10 }}>No notifications yet.</p>
                  ) : (
                    notifs.slice(0, 8).map((n) => (
                      <div className={`notif-item ${n.read ? "" : "unread"}`} key={n.id}>
                        <strong>{n.title}</strong>
                        <p style={{ margin: "3px 0 0", color: "#5d6b64" }}>{n.body}</p>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
            <div className="header-user">
              <span
                className="avatar"
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  padding: 0,
                  lineHeight: 1,
                  flexShrink: 0
                }}
              >
                {initials(user.full_name)}
              </span>
              <div className="user-meta">
                <strong>{user.full_name}</strong>
                <span>{user.email}</span>
              </div>
            </div>
          </div>
        </header>

        {error && <div className="error-message" role="alert">{error}</div>}

        {section === "overview" && (
          <>
            <section className="welcome-banner">
              <div className="welcome-copy">
                <span className="eyebrow">Good to have you here</span>
                <h2>Make your next idea a team effort, {user.full_name.split(" ")[0]}.</h2>
                <p>
                  A thoughtful profile helps people see what you bring. Explore
                  recommended roles tailored to your semantic profile and skills.
                </p>
              </div>
              <button className="button" onClick={() => setSection("discover")} type="button">
                Explore roles <span aria-hidden="true">→</span>
              </button>
            </section>

            <div className="metric-grid">
              <div className="metric-card">
                <span className="metric-label">Open opportunities</span>
                <strong className="metric-value">{roles.length}</strong>
                <span className="metric-note">Across projects looking for people</span>
              </div>
              <div className="metric-card">
                <span className="metric-label">Applications</span>
                <strong className="metric-value">{applications.length}</strong>
                <span className="metric-note">Your current project conversations</span>
              </div>
              <div className="metric-card">
                <span className="metric-label">Profile strength</span>
                <strong className="metric-value">{profileCompletion}%</strong>
                <span className="metric-note">Add detail to improve recommendations</span>
              </div>
            </div>

            {recommendations.length > 0 && (
              <>
                <div className="section-heading">
                  <div>
                    <h2>Recommended for you</h2>
                    <p>Proactive matches ranked by your profile embedding and skill fit.</p>
                  </div>
                </div>
                <div className="role-grid">
                  {recommendations.map((rec) => {
                    const alreadyApplied = appliedRoleIds.has(rec.role_id);
                    return (
                      <article className="role-card" key={`rec-${rec.role_id}`}>
                        <div className="role-card-top">
                          <div>
                            <h3>{rec.title}</h3>
                            <p>{rec.project_name}</p>
                          </div>
                          <span className="score-badge">{Math.round(rec.match_score * 100)}% fit</span>
                        </div>
                        <div className="skill-list">
                          {rec.matched_skills.map((s) => (
                            <span className="skill-chip matched" key={`m-${s}`}>✓ {s}</span>
                          ))}
                          {rec.missing_skills.slice(0, 3).map((s) => (
                            <span className="skill-chip missing" key={`miss-${s}`}>+ {s}</span>
                          ))}
                        </div>
                        <div className="role-card-footer">
                          <span>{titleCase(rec.project_type)}</span>
                          <button
                            className={`button small ${alreadyApplied ? "quiet" : ""}`}
                            disabled={alreadyApplied}
                            onClick={() => applyToRole(rec)}
                            type="button"
                          >
                            {alreadyApplied ? "Applied" : "Apply"}
                          </button>
                        </div>
                      </article>
                    );
                  })}
                </div>
              </>
            )}

            <div className="section-heading">
              <div>
                <h2>Opportunities worth a look</h2>
                <p>Open roles across projects and research teams.</p>
              </div>
              <button className="button secondary small" onClick={() => setSection("discover")} type="button">
                Browse all
              </button>
            </div>
            <RoleGrid
              appliedRoleIds={appliedRoleIds}
              busyRole={busyRole}
              currentUserId={user.user_id}
              emptyMessage={
                roleCatalog.length
                  ? "No open roles are available right now."
                  : "No roles are available yet. Post one from Explore roles or initialize the demo dataset."
              }
              onApply={applyToRole}
              onManage={() => setSection("my-roles")}
              onMatch={findMatches}
              roles={displayedRoles}
              userSkillsLower={userSkillsLower}
            />
          </>
        )}

        {section === "discover" && (
          <>
            <div className="tabs">
              <button
                className={`tab ${discoverTab === "roles" ? "active" : ""}`}
                onClick={() => setDiscoverTab("roles")}
                type="button"
              >
                Open Roles
              </button>
              <button
                className={`tab ${discoverTab === "people" ? "active" : ""}`}
                onClick={() => setDiscoverTab("people")}
                type="button"
              >
                Search People (MongoDB Text Index)
              </button>
            </div>

            {discoverTab === "people" ? (
              <section className="content-card">
                <div className="section-heading" style={{ marginTop: 0 }}>
                  <div>
                    <h2>Search collaborators by keyword</h2>
                    <p>Powered by MongoDB weighted $text index across skills, bio, and resume.</p>
                  </div>
                </div>
                <form className="search-row" onSubmit={searchPeople}>
                  <div className="search-suggestions-wrap">
                    <input
                      className="input"
                      onChange={(e) => {
                        const val = e.target.value;
                        setPeopleQuery(val);
                        if (val.trim().length < 2) setPeopleSuggestions([]);
                        setShowPeopleSuggestions(true);
                      }}
                      onFocus={() => setShowPeopleSuggestions(true)}
                      placeholder="Search by name or skill (e.g. “Avery”, “PyTorch”, “FastAPI”)"
                      value={peopleQuery}
                    />
                    {showPeopleSuggestions && peopleSuggestions.length > 0 && (
                      <div className="search-suggestions-menu" role="listbox">
                        {peopleSuggestions.map((p) => (
                          <button
                            className="search-suggestion-item"
                            key={`psug-${p.user_id}`}
                            onClick={() => {
                              setPeopleHits(peopleSuggestions);
                              setPeopleSearched(true);
                              setShowPeopleSuggestions(false);
                            }}
                            type="button"
                          >
                            <div>
                              <strong style={{ fontSize: 13 }}>{p.full_name}</strong>
                              <span className="muted" style={{ display: "block", fontSize: 11 }}>
                                {p.experience_years} yrs · {p.skills.slice(0, 3).join(", ")}
                              </span>
                            </div>
                            <span className="score-badge">View</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                  <button className="button" disabled={searchingPeople} type="submit">
                    {searchingPeople ? "Searching…" : "Search people"}
                  </button>
                </form>
                <div className="application-list" style={{ marginTop: 18 }}>
                  {peopleSearched && peopleHits.length === 0 ? (
                    <div className="empty-state">
                      No visible members matched &ldquo;{peopleQuery.trim()}&rdquo;. Note that only members who enabled profile visibility appear in search.
                    </div>
                  ) : (
                    peopleHits.map((person) => (
                      <div className="application-row" key={person.user_id}>
                        <div>
                          <h3>{person.full_name}</h3>
                          <p>
                            {person.experience_years} yrs · {person.availability_hours} hrs/wk ·{" "}
                            {person.skills.slice(0, 5).join(", ")}
                          </p>
                        </div>
                        <div style={{ display: "flex", gap: 8 }}>
                          <Link className="button secondary small" href={`/u/${person.user_id}`}>
                            Profile
                          </Link>
                          <button
                            className="button small"
                            onClick={() => startDirectMessage(person.user_id, person.full_name)}
                            type="button"
                          >
                            Message
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </section>
            ) : (
              <>
                <section className="content-card">
                  <div className="section-heading discover-heading" style={{ marginTop: 0 }}>
                    <div>
                      <h2>Find a project that fits</h2>
                      <p>Search by role, skill, project name, or area of work.</p>
                    </div>
                    <button
                      className="button"
                      onClick={() => setShowRoleForm((visible) => !visible)}
                      type="button"
                    >
                      {showRoleForm ? "Cancel" : "Post a role"}
                    </button>
                  </div>
                  <form className="search-row" onSubmit={searchRoles}>
                    <div className="search-suggestions-wrap">
                      <input
                        aria-label="Semantic search for projects and roles"
                        className="input"
                        onChange={(event) => {
                          const val = event.target.value;
                          setQuery(val);
                          if (val.trim().length < 2) setSemanticSuggestions([]);
                          setShowSuggestions(true);
                        }}
                        onFocus={() => setShowSuggestions(true)}
                        placeholder="Describe what you want to build (e.g. “backend pipeline”, “NLP research”, “cloud security”)"
                        value={query}
                      />
                      {showSuggestions && semanticSuggestions.length > 0 && (
                        <div className="search-suggestions-menu" role="listbox">
                          {semanticSuggestions.map((item) => (
                            <button
                              className="search-suggestion-item"
                              key={`sug-${item.role_id}`}
                              onClick={() => {
                                setRoles(semanticSuggestions);
                                setSearchActive(true);
                                setShowSuggestions(false);
                              }}
                              type="button"
                            >
                              <div>
                                <strong style={{ fontSize: 13 }}>{item.title}</strong>
                                <span className="muted" style={{ display: "block", fontSize: 11 }}>
                                  {item.project_name} · {item.skills.slice(0, 3).join(", ")}
                                </span>
                              </div>
                              {typeof item.search_score === "number" && (
                                <span className="score-badge">
                                  {Math.round(item.search_score * 100)}%
                                </span>
                              )}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                    <button className="button" disabled={searchingRoles} type="submit">
                      {searchingRoles ? "Searching…" : "Semantic search"}
                    </button>
                    {searchActive && (
                      <button className="button secondary" onClick={clearRoleSearch} type="button">
                        Clear
                      </button>
                    )}
                  </form>
                  {showRoleForm && (
                    <form className="role-post-form" onSubmit={postRole}>
                      <div className="form-two">
                        <label className="field">
                          Project name
                          <input className="input" maxLength={160} minLength={2} name="project_name" required />
                        </label>
                        <label className="field">
                          Project type
                          <select className="input" name="project_type">
                            {projectTypes.map((type) => (
                              <option key={type} value={type}>{titleCase(type)}</option>
                            ))}
                          </select>
                        </label>
                      </div>
                      <div className="form-two">
                        <label className="field">
                          Role title
                          <input className="input" maxLength={160} minLength={2} name="title" required />
                        </label>
                        <label className="field">
                          Role area
                          <select className="input" name="role_type">
                            {roleTypes.map((type) => (
                              <option key={type} value={type}>
                                {type === "ml" ? "Machine learning" : titleCase(type)}
                              </option>
                            ))}
                          </select>
                        </label>
                      </div>
                      <div className="form-two">
                        <label className="field">
                          Open spots
                          <input className="input" defaultValue={2} max={20} min={1} name="slots_total" type="number" />
                        </label>
                        <label className="field">
                          Minimum experience (years)
                          <input className="input" defaultValue={0} max={70} min={0} name="min_experience" step="0.5" type="number" />
                        </label>
                      </div>
                      <label className="field">
                        Required skills
                        <input
                          className="input"
                          maxLength={2000}
                          name="skills"
                          placeholder="Python, FastAPI, PostgreSQL"
                          required
                        />
                        <span className="muted">Separate skills with commas. Your role will be visible to everyone.</span>
                      </label>
                      <button className="button" disabled={postingRole} type="submit">
                        {postingRole ? "Publishing role…" : "Publish role"}
                      </button>
                    </form>
                  )}
                </section>
                <div className="section-heading" style={{ flexWrap: "wrap" }}>
                  <div>
                    <h2>{screenedRoles.length} {searchActive ? "semantic " : "open "}{screenedRoles.length === 1 ? "role" : "roles"}</h2>
                    <p>Green chips show skills you already have; amber chips show skill gaps.</p>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    {(["all", "others", "mine"] as const).map((filter) => (
                      <button
                        className={`button small ${roleOwnerFilter === filter ? "" : "secondary"}`}
                        key={filter}
                        onClick={() => setRoleOwnerFilter(filter)}
                        type="button"
                      >
                        {filter === "all" ? "All roles" : filter === "others" ? "From others" : "Opened by me"}
                      </button>
                    ))}
                  </div>
                </div>
                <RoleGrid
                  appliedRoleIds={appliedRoleIds}
                  busyRole={busyRole}
                  currentUserId={user.user_id}
                  emptyMessage={
                    roleCatalog.length
                      ? `No roles matched the current filter.`
                      : "There are no roles to search yet."
                  }
                  onApply={applyToRole}
                  onManage={() => setSection("my-roles")}
                  onMatch={findMatches}
                  roles={displayedRoles}
                  userSkillsLower={userSkillsLower}
                />
                {activeRole !== null && (
                  <section className="match-panel">
                    <h3>People whose experience complements this role</h3>
                    {matches.length === 0 ? (
                      <div className="empty-state">No profile-visible matches were found for this role yet.</div>
                    ) : matches.map((candidate, index) => (
                      <div className="match-row" key={`${candidate.name}-${index}`}>
                        <span className={`avatar ${index % 2 ? "warm" : ""}`}>{initials(candidate.name)}</span>
                        <div>
                          <strong>{candidate.name}</strong>
                          <span>
                            {candidate.experience_years} yrs · {candidate.availability_hours} hrs/week
                            {candidate.endorsement_count ? ` · ${candidate.endorsement_count} endorsements` : ""}
                          </span>
                          <span>{candidate.skills.slice(0, 4).join(" · ") || "Skills not listed"}</span>
                        </div>
                        <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 8 }}>
                          <span className="match-score">{Math.round(candidate.final_score * 100)}% match</span>
                          {candidate.user_id && (
                            <>
                              <Link className="button secondary small" href={`/u/${candidate.user_id}`}>
                                View
                              </Link>
                              <button
                                className="button small"
                                onClick={() => startDirectMessage(candidate.user_id!, candidate.name, activeRole)}
                                type="button"
                              >
                                Message
                              </button>
                            </>
                          )}
                        </div>
                      </div>
                    ))}
                  </section>
                )}
              </>
            )}
          </>
        )}

        {section === "my-roles" && (
          <div style={{ display: "grid", gap: 18 }}>
            <section className="content-card">
              <div className="profile-heading">
                <div>
                  <h2>Roles you posted</h2>
                  <p>Review applicants, accept or reject candidates, and enrich project context.</p>
                </div>
              </div>
              {ownedRoles.length === 0 ? (
                <div className="empty-state">
                  <strong>You haven&apos;t posted any roles yet.</strong>
                  Go to Explore roles and click &ldquo;Post a role&rdquo; to recruit collaborators.
                </div>
              ) : (
                <div className="application-list">
                  {ownedRoles.map((role) => (
                    <div className="application-row" key={role.role_id} style={{ flexWrap: "wrap" }}>
                      <div>
                        <h3>{role.title} · {role.project_name}</h3>
                        <p>
                          {role.slots_filled}/{role.slots_total} spots filled · {role.pending_applications} pending · {role.accepted_applications} accepted
                        </p>
                      </div>
                      <div style={{ display: "flex", gap: 8 }}>
                        <button
                          className="button secondary small"
                          onClick={() =>
                            setShowContextForm(showContextForm === role.project_id ? null : role.project_id)
                          }
                          type="button"
                        >
                          Project Context
                        </button>
                        <button
                          className="button small"
                          onClick={() => openApplicants(role)}
                          type="button"
                        >
                          Review Applicants ({role.total_applications})
                        </button>
                      </div>
                      {showContextForm === role.project_id && (
                        <form
                          className="role-post-form"
                          onSubmit={(e) => saveProjectContext(e, role.project_id)}
                          style={{ width: "100%" }}
                        >
                          <label className="field">
                            Project description (stored in MongoDB project_context)
                            <textarea className="textarea" name="description" required placeholder="Describe goals and problem domain..." />
                          </label>
                          <div className="form-two">
                            <label className="field">
                              Team culture
                              <input className="input" name="team_culture" placeholder="Async-first, weekly demos" />
                            </label>
                            <label className="field">
                              Technologies (comma separated)
                              <input className="input" name="required_technologies" placeholder="Python, React, MongoDB" />
                            </label>
                          </div>
                          <label className="field">
                            Tech stack notes
                            <input className="input" name="tech_stack_notes" placeholder="FastAPI backend with Next.js frontend" />
                          </label>
                          <button className="button small" type="submit">Save Project Context</button>
                        </form>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>

            {selectedOwnedRole && (
              <section className="content-card">
                <div className="profile-heading">
                  <div>
                    <h2>Applicants for {selectedOwnedRole.title}</h2>
                    <p>{selectedOwnedRole.project_name}</p>
                  </div>
                </div>
                {roleApplicants.length === 0 ? (
                  <div className="empty-state">No applications submitted for this role yet.</div>
                ) : (
                  <div className="application-list">
                    {roleApplicants.map((app) => (
                      <div className="application-row" key={app.application_id} style={{ flexWrap: "wrap" }}>
                        <div>
                          <h3>{app.full_name}</h3>
                          <p>
                            {app.experience_years} yrs · {app.availability_hours} hrs/wk ·{" "}
                            {app.skills.slice(0, 5).join(", ")}
                          </p>
                          {app.bio && <p style={{ color: "#3d4a42", marginTop: 6 }}>{app.bio}</p>}
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                          {app.assessment && (
                            <span className={`status-pill ${app.assessment.passed ? "accepted" : "rejected"}`}>
                              Quiz: {app.assessment.score}/{app.assessment.total} ({app.assessment.percentage}%)
                            </span>
                          )}
                          <span className={`status-pill ${app.status}`}>{titleCase(app.status)}</span>
                          <button
                            className="button secondary small"
                            onClick={() => startDirectMessage(app.user_id, app.full_name, selectedOwnedRole.role_id)}
                            type="button"
                          >
                            Message
                          </button>
                          {app.status === "pending" && (
                            <>
                              <button
                                className="button small"
                                onClick={() => handleApplicationDecision(app.application_id, "accepted")}
                                type="button"
                              >
                                Accept
                              </button>
                              <button
                                className="button secondary small"
                                onClick={() => handleApplicationDecision(app.application_id, "rejected")}
                                type="button"
                              >
                                Reject
                              </button>
                            </>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}
          </div>
        )}

        {section === "teams" && (
          <div style={{ display: "grid", gap: 18 }}>
            <section className="content-card">
              <div className="profile-heading">
                <div>
                  <h2>Your project teams</h2>
                  <p>Projects you own or have been accepted into.</p>
                </div>
              </div>
              {myProjects.length === 0 ? (
                <div className="empty-state">Join a project or post a role to form a team.</div>
              ) : (
                <div className="application-list">
                  {myProjects.map((proj) => (
                    <div className="application-row" key={proj.project_id}>
                      <div>
                        <h3>{proj.name}</h3>
                        <p>{titleCase(proj.project_type)} · {proj.is_owner ? "Owner" : "Team Member"}</p>
                      </div>
                      <button
                        className="button small"
                        onClick={() => openTeam(proj.project_id)}
                        type="button"
                      >
                        Open Team Workspace
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {selectedTeam && (
              <section className="content-card">
                <div className="profile-heading">
                  <div>
                    <h2>{selectedTeam.project.name} — Team</h2>
                    <p>Led by {selectedTeam.project.owner_name}</p>
                  </div>
                </div>

                {selectedTeam.context?.description && (
                  <p style={{ fontSize: 13, lineHeight: 1.6, color: "#425048", marginBottom: 16 }}>
                    {selectedTeam.context.description}
                  </p>
                )}

                <h3 style={{ fontSize: 14, margin: "12px 0 8px" }}>Accepted Members ({selectedTeam.members.length})</h3>
                <div className="application-list">
                  {selectedTeam.members.map((m) => (
                    <div className="application-row" key={`${m.user_id}-${m.role_title}`}>
                      <div>
                        <h3>{m.full_name} — {m.role_title}</h3>
                        <p>{m.skills.join(", ") || "No skills listed"}</p>
                      </div>
                      <div style={{ display: "flex", gap: 8 }}>
                        <button
                          className="button secondary small"
                          onClick={() => startDirectMessage(m.user_id, m.full_name)}
                          type="button"
                        >
                          Message
                        </button>
                        {m.user_id !== user.user_id && (
                          <button
                            className="button small"
                            onClick={() => setEndorseTarget({ user_id: m.user_id, full_name: m.full_name })}
                            type="button"
                          >
                            Endorse
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                {endorseTarget && (
                  <form className="role-post-form" onSubmit={submitEndorsement}>
                    <strong>Endorse {endorseTarget.full_name}</strong>
                    <div className="form-two">
                      <label className="field">
                        Skill
                        <input className="input" name="skill" placeholder="Python" required />
                      </label>
                      <label className="field">
                        Comment
                        <input className="input" name="comment" placeholder="Great collaboration on the API!" />
                      </label>
                    </div>
                    <div style={{ display: "flex", gap: 8 }}>
                      <button className="button small" type="submit">Submit Endorsement</button>
                      <button className="button secondary small" onClick={() => setEndorseTarget(null)} type="button">Cancel</button>
                    </div>
                  </form>
                )}

                <h3 style={{ fontSize: 14, margin: "20px 0 8px" }}>Milestones</h3>
                <div className="application-list">
                  {selectedTeam.milestones.map((ms) => (
                    <div className="application-row" key={ms.milestone_id}>
                      <div>
                        <h3 style={{ textDecoration: ms.completed ? "line-through" : "none" }}>{ms.title}</h3>
                        <p>Due {new Date(ms.due_at).toLocaleDateString()}</p>
                      </div>
                      {selectedTeam.is_owner ? (
                        <button
                          className={`button small ${ms.completed ? "secondary" : ""}`}
                          onClick={() => toggleMilestone(ms.milestone_id, ms.completed, selectedTeam.project.project_id)}
                          type="button"
                        >
                          {ms.completed ? "Completed ✓" : "Mark Done"}
                        </button>
                      ) : (
                        <span className={`status-pill ${ms.completed ? "accepted" : "pending"}`}>
                          {ms.completed ? "Done" : "In progress"}
                        </span>
                      )}
                    </div>
                  ))}
                </div>
                {selectedTeam.is_owner && (
                  <form
                    className="search-row"
                    onSubmit={(e) => addMilestone(e, selectedTeam.project.project_id)}
                    style={{ marginTop: 12 }}
                  >
                    <input className="input" name="title" placeholder="New milestone title" required />
                    <input className="input" name="due_at" required type="date" />
                    <button className="button small" type="submit">Add</button>
                  </form>
                )}
              </section>
            )}
          </div>
        )}

        {section === "messages" && (
          <section className="content-card">
            <div className="split-grid">
              <div className="thread-list">
                <strong style={{ fontSize: 13, marginBottom: 4 }}>Conversations</strong>
                {threads.length === 0 && !composeRecipient ? (
                  <p className="muted" style={{ fontSize: 12 }}>
                    No messages yet. Message a matched candidate or applicant to start a conversation.
                  </p>
                ) : (
                  threads.map((t) => (
                    <button
                      className={`thread-item ${activeThread?.thread_id === t.thread_id ? "active" : ""}`}
                      key={t.thread_id}
                      onClick={() => openThread(t)}
                      type="button"
                    >
                      <div style={{ display: "flex", justifyContent: "space-between" }}>
                        <strong style={{ fontSize: 13 }}>{t.other_user_name}</strong>
                        {t.unread_count > 0 && <span className="nav-badge">{t.unread_count}</span>}
                      </div>
                      <p className="muted" style={{ margin: "4px 0 0", fontSize: 11, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {t.last_body}
                      </p>
                    </button>
                  ))
                )}
              </div>

              <div style={{ display: "flex", flexDirection: "column", minHeight: 360, border: "1px solid var(--line)", borderRadius: 10, padding: 14 }}>
                {activeThread || composeRecipient ? (
                  <>
                    <div style={{ borderBottom: "1px solid var(--line)", paddingBottom: 10, marginBottom: 12 }}>
                      <strong>{activeThread?.other_user_name ?? composeRecipient?.name}</strong>
                    </div>
                    <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 8, overflowY: "auto", maxHeight: 340, marginBottom: 12 }}>
                      {threadMessages.map((msg) => (
                        <div
                          className={`message-bubble ${msg.sender_id === user.user_id ? "mine" : "theirs"}`}
                          key={msg.id}
                        >
                          {msg.body}
                        </div>
                      ))}
                    </div>
                    <form className="search-row" onSubmit={sendMessage}>
                      <input
                        className="input"
                        onChange={(e) => setMessageDraft(e.target.value)}
                        placeholder="Write a message..."
                        value={messageDraft}
                      />
                      <button className="button small" type="submit">Send</button>
                    </form>
                  </>
                ) : (
                  <div className="empty-state">Select a conversation to view messages.</div>
                )}
              </div>
            </div>
          </section>
        )}

        {section === "profile" && (
          <div style={{ display: "grid", gap: 18 }}>
            <section className="content-card">
              <div className="profile-heading">
                <div>
                  <h2>Tell people how you like to work</h2>
                  <p>Your profile helps teams understand your experience and interests.</p>
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  {profile.profile_visible && (
                    <Link className="button secondary small" href={`/u/${user.user_id}`}>
                      View public profile
                    </Link>
                  )}
                  <span className="score-badge">{profileCompletion}% complete</span>
                </div>
              </div>
              <form className="profile-form" onSubmit={saveProfile}>
                <label className="field">
                  Full name
                  <input
                    className="input"
                    defaultValue={profile.full_name}
                    maxLength={120}
                    minLength={2}
                    name="full_name"
                    required
                  />
                </label>
                <div className="form-two">
                  <label className="field">
                    Experience (years)
                    <input
                      className="input"
                      defaultValue={profile.experience_years}
                      max={70}
                      min={0}
                      name="experience_years"
                      step="0.5"
                      type="number"
                    />
                  </label>
                  <label className="field">
                    Weekly availability (hours)
                    <input
                      className="input"
                      defaultValue={profile.availability_hours}
                      max={80}
                      min={0}
                      name="availability_hours"
                      type="number"
                    />
                  </label>
                </div>
                <label className="field">
                  About you
                  <textarea
                    className="textarea"
                    defaultValue={profile.bio}
                    maxLength={5000}
                    name="bio"
                    placeholder="A short introduction: what you do, what interests you, and how you work best."
                  />
                </label>
                <label className="field">
                  Skills
                  <input
                    className="input"
                    defaultValue={profile.skills.join(", ")}
                    name="skills"
                    placeholder="Python, product design, data analysis"
                  />
                  <span className="muted">Separate skills with commas.</span>
                </label>
                <label className="field">
                  Selected projects
                  <textarea
                    className="textarea"
                    defaultValue={profile.projects.join("\n")}
                    name="projects"
                    placeholder="One project per line"
                  />
                </label>
                <label className="field">
                  Experience and interests
                  <textarea
                    className="textarea"
                    defaultValue={profile.resume_text}
                    maxLength={20000}
                    name="resume_text"
                    placeholder="Add relevant experience, tools you know, or the kinds of problems you enjoy solving."
                  />
                </label>
                <label className="visibility-row">
                  <input defaultChecked={profile.profile_visible} name="profile_visible" type="checkbox" />
                  Make my profile available for teammate matching &amp; public link
                </label>
                <div>
                  <button className="button" disabled={busyProfile} type="submit">
                    {busyProfile ? "Saving profile…" : "Save profile"}
                  </button>
                </div>
              </form>
            </section>

            {auditHistory.length > 0 && (
              <section className="content-card">
                <h3 style={{ margin: "0 0 10px", fontSize: 15 }}>Recent profile changes (MongoDB Audit Log · 90d TTL)</h3>
                <div className="application-list">
                  {auditHistory.slice(0, 5).map((entry) => (
                    <div className="application-row" key={entry.id}>
                      <div>
                        <strong>{titleCase(entry.action)}</strong>
                        <p>Changed: {entry.changed_fields.join(", ")}</p>
                      </div>
                      <span className="muted" style={{ fontSize: 11 }}>
                        {new Date(entry.timestamp).toLocaleString()}
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {section === "applications" && (
          <section className="content-card">
            <div className="profile-heading">
              <div>
                <h2>Applications and project conversations</h2>
                <p>Keep track of the roles you have applied to.</p>
              </div>
              <span className="score-badge">{applications.length} total</span>
            </div>
            {applications.length === 0 ? (
              <div className="empty-state">
                <strong>Your next project could start here.</strong>
                Explore opportunities and apply to a role that feels like a good fit.
                <p><button className="button small" onClick={() => setSection("discover")} type="button">Explore roles</button></p>
              </div>
            ) : (
              <div className="application-list">
                {applications.map((application) => (
                  <div className="application-row" key={application.application_id}>
                    <div>
                      <h3>{application.role_title}</h3>
                      <p>{application.project_name} · Applied {new Date(application.applied_at).toLocaleDateString()}</p>
                    </div>
                    <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                      {application.assessment && (
                        <span className={`status-pill ${application.assessment.passed ? "accepted" : "rejected"}`}>
                          Quiz: {application.assessment.score}/{application.assessment.total} ({application.assessment.percentage}%)
                        </span>
                      )}
                      <span className={`status-pill ${application.status}`}>{titleCase(application.status)}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {section === "insights" && (
          <div style={{ display: "grid", gap: 18 }}>
            {platformInsights && (
              <>
                <div className="metric-grid">
                  <div className="metric-card">
                    <span className="metric-label">Embedding coverage (MongoDB)</span>
                    <strong className="metric-value">{platformInsights.embedding_coverage.coverage_pct}%</strong>
                    <span className="metric-note">
                      {platformInsights.embedding_coverage.with_embedding} / {platformInsights.embedding_coverage.total_profiles} profiles indexed
                    </span>
                  </div>
                  <div className="metric-card">
                    <span className="metric-label">Total applications (PostgreSQL)</span>
                    <strong className="metric-value">{platformInsights.application_funnel.total_applications}</strong>
                    <span className="metric-note">
                      {platformInsights.application_funnel.accepted} accepted · {platformInsights.application_funnel.pending} pending
                    </span>
                  </div>
                  <div className="metric-card">
                    <span className="metric-label">Top skill in supply (MongoDB $unwind)</span>
                    <strong className="metric-value">
                      {platformInsights.skill_supply[0]?.skill ?? "—"}
                    </strong>
                    <span className="metric-note">
                      {platformInsights.skill_supply[0]?.count ?? 0} member profiles
                    </span>
                  </div>
                </div>

                <section className="content-card">
                  <div className="profile-heading">
                    <div>
                      <h2>Skill demand vs. supply gap</h2>
                      <p>Cross-database analytics: open role requirements (PostgreSQL) vs member portfolios (MongoDB).</p>
                    </div>
                  </div>
                  <div className="application-list">
                    {platformInsights.skill_demand_gap.map((row) => (
                      <div className="application-row" key={row.skill} style={{ display: "block" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                          <strong>{titleCase(row.skill)}</strong>
                          <span className="muted" style={{ fontSize: 12 }}>
                            {row.demand} open roles · {row.supply} candidates
                          </span>
                        </div>
                        <div className="bar-track">
                          <div
                            className="bar-fill"
                            style={{ width: `${Math.min(100, Math.round((row.supply / Math.max(1, row.demand * 15)) * 100))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
              </>
            )}

            <section className="content-card">
              <div className="profile-heading">
                <div>
                  <h2>Project activity (PostgreSQL View)</h2>
                  <p>Live snapshot from project_application_summary.</p>
                </div>
              </div>
              {analytics.length === 0 ? (
                <div className="empty-state">Project insights will appear as teams receive applications.</div>
              ) : (
                <div className="application-list">
                  {analytics.map((project) => (
                    <div className="application-row" key={project.project_id}>
                      <div>
                        <h3>{project.name}</h3>
                        <p>{project.total_applications} applications · {project.pending} awaiting a response</p>
                      </div>
                      <span className="status-pill accepted">{project.accepted} accepted</span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        )}
      </section>

      {activeAssessment && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card">
            <div className="profile-heading" style={{ marginBottom: 14 }}>
              <div>
                <span className="eyebrow">Role Knowledge Check</span>
                <h2 style={{ marginTop: 6 }}>{activeAssessment.role.title}</h2>
                <p>Complete this 3-question evaluation to submit your application.</p>
              </div>
              <button
                className="button secondary small"
                onClick={() => setActiveAssessment(null)}
                type="button"
              >
                Cancel
              </button>
            </div>
            <form onSubmit={submitApplicationWithAssessment} style={{ display: "grid", gap: 16 }}>
              {modalError && <div className="error-message" role="alert">{modalError}</div>}
              {activeAssessment.questions.map((q, qIdx) => (
                <div key={q.index} style={{ display: "grid", gap: 8 }}>
                  <strong style={{ fontSize: 13 }}>
                    {qIdx + 1}. [{q.topic}] {q.question}
                  </strong>
                  {q.options.map((opt, oIdx) => {
                    const checked = activeAssessment.answers[qIdx] === oIdx;
                    return (
                      <label className={`quiz-option ${checked ? "selected" : ""}`} key={oIdx}>
                        <input
                          checked={checked}
                          name={`q-${qIdx}`}
                          onChange={() =>
                            setActiveAssessment((prev) => {
                              if (!prev) return null;
                              const next = [...prev.answers];
                              next[qIdx] = oIdx;
                              return { ...prev, answers: next };
                            })
                          }
                          type="radio"
                        />
                        <span>{opt}</span>
                      </label>
                    );
                  })}
                </div>
              ))}
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
                <button className="button secondary" onClick={() => setActiveAssessment(null)} type="button">
                  Cancel
                </button>
                <button className="button" disabled={submittingApplication} type="submit">
                  {submittingApplication ? "Submitting…" : "Submit Application"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {notice && <div className="toast" role="status">{notice}</div>}
    </main>
  );
}

function RoleGrid({
  roles,
  appliedRoleIds,
  busyRole,
  currentUserId,
  emptyMessage,
  onApply,
  onManage,
  onMatch,
  userSkillsLower,
}: {
  roles: Role[];
  appliedRoleIds: Set<number>;
  busyRole: number | null;
  currentUserId: number;
  emptyMessage: string;
  onApply: (role: Role) => void;
  onManage: () => void;
  onMatch: (role: Role) => void;
  userSkillsLower: Set<string>;
}) {
  if (!roles.length) {
    return (
      <section className="content-card empty-state">
        <strong>{emptyMessage}</strong>
      </section>
    );
  }

  return (
    <div className="role-grid">
      {roles.map((role) => {
        const remaining = Math.max(0, role.slots_total - role.slots_filled);
        const alreadyApplied = appliedRoleIds.has(role.role_id);
        const isMine = role.owner_id === currentUserId;
        return (
          <article className="role-card" key={role.role_id}>
            <div className="role-card-top">
              <div>
                <h3>{role.title}</h3>
                <p>{role.project_name}</p>
              </div>
              <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 4 }}>
                <span className="role-availability">{remaining} {remaining === 1 ? "spot" : "spots"}</span>
                {isMine && <span className="status-pill accepted">Opened by you</span>}
                {typeof role.search_score === "number" && (
                  <span className="score-badge">{Math.round(role.search_score * 100)}% match</span>
                )}
              </div>
            </div>
            <div className="skill-list">
              {role.skills.slice(0, 4).map((skill) => {
                const hasSkill = userSkillsLower.has(skill.toLowerCase());
                return (
                  <span
                    className={`skill-chip ${userSkillsLower.size > 0 ? (hasSkill ? "matched" : "missing") : ""}`}
                    key={skill}
                  >
                    {userSkillsLower.size > 0 ? (hasSkill ? "✓ " : "+ ") : ""}
                    {skill}
                  </span>
                );
              })}
              <span className="skill-chip">{titleCase(role.project_type)}</span>
            </div>
            <div className="role-card-footer">
              <button
                className="button secondary small"
                disabled={busyRole === role.role_id}
                onClick={() => onMatch(role)}
                type="button"
              >
                {busyRole === role.role_id ? "Finding people…" : "Find teammates"}
              </button>
              {isMine ? (
                <button className="button small" onClick={onManage} type="button">
                  Manage
                </button>
              ) : (
                <button
                  className={`button small ${alreadyApplied ? "quiet" : ""}`}
                  disabled={alreadyApplied || remaining === 0}
                  onClick={() => onApply(role)}
                  type="button"
                >
                  {alreadyApplied ? "Applied" : remaining === 0 ? "Full" : "Apply"}
                </button>
              )}
            </div>
          </article>
        );
      })}
    </div>
  );
}
