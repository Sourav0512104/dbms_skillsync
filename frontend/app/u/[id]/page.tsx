import Link from "next/link";

type PublicProfile = {
  user_id: number;
  full_name: string;
  experience_years: number;
  bio: string;
  projects: string[];
  skills: string[];
  endorsements: {
    total: number;
    by_skill: Record<string, number>;
    endorsements: {
      id?: string;
      endorser_name?: string;
      skill: string;
      project_name?: string;
      comment?: string;
      created_at?: string;
    }[];
  };
};

async function fetchPublicProfile(id: string): Promise<PublicProfile | null> {
  const apiUrl = process.env.API_INTERNAL_URL ?? "http://localhost:8000";
  try {
    const res = await fetch(`${apiUrl}/public/profiles/${encodeURIComponent(id)}`, {
      cache: "no-store",
    });
    if (!res.ok) return null;
    return (await res.json()) as PublicProfile;
  } catch {
    return null;
  }
}

export default async function PublicProfilePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const profile = await fetchPublicProfile(id);

  return (
    <main className="landing" style={{ paddingBottom: 80 }}>
      <nav className="landing-nav">
        <Link className="wordmark" href="/">
          <span className="brand-mark">S</span>
          SkillSync
        </Link>
        <div className="nav-links">
          <Link href="/dashboard">Workspace</Link>
          <Link className="button small" href="/login">Sign in</Link>
        </div>
      </nav>

      <section style={{ width: "min(820px, calc(100% - 32px))", margin: "28px auto" }}>
        {!profile ? (
          <div className="content-card empty-state">
            <strong>Public profile unavailable</strong>
            This member profile is either private or does not exist.
            <p style={{ marginTop: 14 }}>
              <Link className="button small" href="/dashboard">Return to SkillSync</Link>
            </p>
          </div>
        ) : (
          <div style={{ display: "grid", gap: 18 }}>
            <section className="content-card">
              <div className="profile-heading" style={{ marginBottom: 12 }}>
                <div>
                  <span className="eyebrow">Public Member Profile</span>
                  <h1 style={{ margin: "8px 0 4px", fontSize: 28 }}>{profile.full_name}</h1>
                  <p className="muted" style={{ margin: 0, fontSize: 13 }}>
                    {profile.experience_years} years experience · {profile.endorsements.total} peer{" "}
                    {profile.endorsements.total === 1 ? "endorsement" : "endorsements"}
                  </p>
                </div>
                <span className="score-badge">Verified Portfolio</span>
              </div>
              {profile.bio && (
                <p style={{ lineHeight: 1.7, color: "#3f4c45", fontSize: 14 }}>{profile.bio}</p>
              )}
              <div className="skill-list">
                {profile.skills.map((skill) => {
                  const count = profile.endorsements.by_skill[skill] ?? 0;
                  return (
                    <span className="skill-chip matched" key={skill}>
                      {skill}
                      {count > 0 ? ` · ${count}★` : ""}
                    </span>
                  );
                })}
              </div>
            </section>

            {profile.projects.length > 0 && (
              <section className="content-card">
                <h2 style={{ margin: "0 0 12px", fontSize: 17 }}>Selected Projects</h2>
                <div className="application-list">
                  {profile.projects.map((proj, idx) => (
                    <div className="application-row" key={idx}>
                      <strong>{proj}</strong>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {profile.endorsements.endorsements.length > 0 && (
              <section className="content-card">
                <h2 style={{ margin: "0 0 12px", fontSize: 17 }}>Peer Endorsements</h2>
                <div className="application-list">
                  {profile.endorsements.endorsements.map((end, idx) => (
                    <div className="application-row" key={end.id ?? idx} style={{ display: "block" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <strong>{end.skill}</strong>
                        <span className="muted" style={{ fontSize: 11 }}>
                          by {end.endorser_name ?? "Teammate"} on {end.project_name ?? "Project"}
                        </span>
                      </div>
                      {end.comment && (
                        <p style={{ marginTop: 6, fontSize: 13, color: "#425048" }}>{end.comment}</p>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}
      </section>
    </main>
  );
}
