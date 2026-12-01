import os

# Script to generate a high quality vector SVG and vector PDF for SkillSync MongoDB Schema

svg_content = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1350" width="1000" height="1350" style="background:#f8fafc; font-family:-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;">
  <defs>
    <marker id="arrow-blue" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb" />
    </marker>
    <marker id="arrow-purple" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#7c3aed" />
    </marker>
    <marker id="arrow-teal" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0d9488" />
    </marker>
    <marker id="arrow-orange" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#ea580c" />
    </marker>
  </defs>

  <!-- Title -->
  <text x="35" y="45" font-size="20" font-weight="700" fill="#1e3a8a">SkillSync — Document Schema (MongoDB NoSQL, Polyglot Architecture)</text>

  <!-- 1. USER_PORTFOLIOS -->
  <g transform="translate(35, 75)">
    <rect x="0" y="0" width="150" height="22" fill="#1a2b49" />
    <text x="10" y="16" fill="#ffffff" font-size="11" font-weight="700" letter-spacing="0.5">USER_PORTFOLIOS</text>
    
    <g transform="translate(0, 22)">
      <!-- _id -->
      <rect x="0" y="0" width="55" height="26" fill="#dbeafe" stroke="#7b91b5" />
      <text x="16" y="17" font-size="11" font-family="monospace" text-decoration="underline" font-weight="600" fill="#1e293b">_id</text>
      <!-- user_id -->
      <rect x="55" y="0" width="115" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="63" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">user_id (UNIQUE)</text>
      <!-- bio -->
      <rect x="170" y="0" width="55" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="187" y="17" font-size="11" font-family="monospace" fill="#1e293b">bio</text>
      <!-- resume_text -->
      <rect x="225" y="0" width="95" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="233" y="17" font-size="11" font-family="monospace" fill="#1e293b">resume_text</text>
      <!-- projects[] -->
      <rect x="320" y="0" width="85" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="328" y="17" font-size="11" font-family="monospace" fill="#1e293b">projects[]</text>
      <!-- skills_text[] -->
      <rect x="405" y="0" width="100" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="412" y="17" font-size="11" font-family="monospace" fill="#1e293b">skills_text[]</text>
      <!-- embedding -->
      <rect x="505" y="0" width="165" height="26" fill="#f1f5f9" stroke="#7b91b5" />
      <text x="513" y="17" font-size="11" font-family="monospace" fill="#1e293b">embedding [384-D Vector]</text>
      <!-- updated_at -->
      <rect x="670" y="0" width="85" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="678" y="17" font-size="11" font-family="monospace" fill="#1e293b">updated_at</text>
    </g>
  </g>

  <!-- 2. PROJECT_CONTEXT -->
  <g transform="translate(35, 175)">
    <rect x="0" y="0" width="140" height="22" fill="#1a2b49" />
    <text x="10" y="16" fill="#ffffff" font-size="11" font-weight="700" letter-spacing="0.5">PROJECT_CONTEXT</text>
    
    <g transform="translate(0, 22)">
      <!-- _id -->
      <rect x="0" y="0" width="55" height="26" fill="#dbeafe" stroke="#7b91b5" />
      <text x="16" y="17" font-size="11" font-family="monospace" text-decoration="underline" font-weight="600" fill="#1e293b">_id</text>
      <!-- project_id -->
      <rect x="55" y="0" width="130" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="62" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">project_id (UNIQUE)</text>
      <!-- owner_id -->
      <rect x="185" y="0" width="75" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="193" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">owner_id</text>
      <!-- description -->
      <rect x="260" y="0" width="95" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="268" y="17" font-size="11" font-family="monospace" fill="#1e293b">description</text>
      <!-- required_technologies[] -->
      <rect x="355" y="0" width="165" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="362" y="17" font-size="11" font-family="monospace" fill="#1e293b">required_technologies[]</text>
      <!-- team_culture -->
      <rect x="520" y="0" width="95" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="528" y="17" font-size="11" font-family="monospace" fill="#1e293b">team_culture</text>
      <!-- context_embedding -->
      <rect x="615" y="0" width="155" height="26" fill="#f1f5f9" stroke="#7b91b5" />
      <text x="622" y="17" font-size="11" font-family="monospace" fill="#1e293b">context_embedding [384]</text>
    </g>
  </g>

  <!-- 3. NOTIFICATIONS -->
  <g transform="translate(35, 275)">
    <rect x="0" y="0" width="125" height="22" fill="#1a2b49" />
    <text x="10" y="16" fill="#ffffff" font-size="11" font-weight="700" letter-spacing="0.5">NOTIFICATIONS</text>
    
    <g transform="translate(0, 22)">
      <!-- _id -->
      <rect x="0" y="0" width="55" height="26" fill="#dbeafe" stroke="#7b91b5" />
      <text x="16" y="17" font-size="11" font-family="monospace" text-decoration="underline" font-weight="600" fill="#1e293b">_id</text>
      <!-- user_id -->
      <rect x="55" y="0" width="75" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="63" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">user_id</text>
      <!-- type -->
      <rect x="130" y="0" width="65" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="145" y="17" font-size="11" font-family="monospace" fill="#1e293b">type</text>
      <!-- title -->
      <rect x="195" y="0" width="75" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="212" y="17" font-size="11" font-family="monospace" fill="#1e293b">title</text>
      <!-- body -->
      <rect x="270" y="0" width="85" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="295" y="17" font-size="11" font-family="monospace" fill="#1e293b">body</text>
      <!-- data -->
      <rect x="355" y="0" width="180" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="363" y="17" font-size="11" font-family="monospace" fill="#1e293b">data {role_id, applicant, link}</text>
      <!-- read -->
      <rect x="535" y="0" width="60" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="548" y="17" font-size="11" font-family="monospace" fill="#1e293b">read</text>
      <!-- created_at (TTL) -->
      <rect x="595" y="0" width="145" height="26" fill="#fee2e2" stroke="#7b91b5" />
      <text x="602" y="17" font-size="11" font-family="monospace" fill="#991b1b">created_at (TTL 30d)</text>
    </g>
  </g>

  <!-- 4. MESSAGES -->
  <g transform="translate(35, 375)">
    <rect x="0" y="0" width="105" height="22" fill="#1a2b49" />
    <text x="10" y="16" fill="#ffffff" font-size="11" font-weight="700" letter-spacing="0.5">MESSAGES</text>
    
    <g transform="translate(0, 22)">
      <!-- _id -->
      <rect x="0" y="0" width="55" height="26" fill="#dbeafe" stroke="#7b91b5" />
      <text x="16" y="17" font-size="11" font-family="monospace" text-decoration="underline" font-weight="600" fill="#1e293b">_id</text>
      <!-- thread_id -->
      <rect x="55" y="0" width="115" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="63" y="17" font-size="11" font-family="monospace" fill="#1e293b">thread_id [IDX]</text>
      <!-- sender_id -->
      <rect x="170" y="0" width="85" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="178" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">sender_id</text>
      <!-- recipient_id -->
      <rect x="255" y="0" width="100" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="262" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">recipient_id</text>
      <!-- body -->
      <rect x="355" y="0" width="115" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="390" y="17" font-size="11" font-family="monospace" fill="#1e293b">body</text>
      <!-- read -->
      <rect x="470" y="0" width="55" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="483" y="17" font-size="11" font-family="monospace" fill="#1e293b">read</text>
      <!-- created_at -->
      <rect x="525" y="0" width="95" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="533" y="17" font-size="11" font-family="monospace" fill="#1e293b">created_at</text>
    </g>
  </g>

  <!-- 5. ENDORSEMENTS -->
  <g transform="translate(35, 475)">
    <rect x="0" y="0" width="125" height="22" fill="#1a2b49" />
    <text x="10" y="16" fill="#ffffff" font-size="11" font-weight="700" letter-spacing="0.5">ENDORSEMENTS</text>
    
    <g transform="translate(0, 22)">
      <!-- _id -->
      <rect x="0" y="0" width="55" height="26" fill="#dbeafe" stroke="#7b91b5" />
      <text x="16" y="17" font-size="11" font-family="monospace" text-decoration="underline" font-weight="600" fill="#1e293b">_id</text>
      <!-- endorser_id -->
      <rect x="55" y="0" width="95" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="63" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">endorser_id</text>
      <!-- endorsed_id -->
      <rect x="150" y="0" width="95" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="157" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">endorsed_id</text>
      <!-- skill -->
      <rect x="245" y="0" width="85" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="268" y="17" font-size="11" font-family="monospace" fill="#1e293b">skill</text>
      <!-- project_id -->
      <rect x="330" y="0" width="85" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="338" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">project_id</text>
      <!-- comment -->
      <rect x="415" y="0" width="105" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="438" y="17" font-size="11" font-family="monospace" fill="#1e293b">comment</text>
      <!-- created_at -->
      <rect x="520" y="0" width="85" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="528" y="17" font-size="11" font-family="monospace" fill="#1e293b">created_at</text>
    </g>
  </g>

  <!-- 6. PROFILE_AUDIT_LOG -->
  <g transform="translate(35, 575)">
    <rect x="0" y="0" width="165" height="22" fill="#1a2b49" />
    <text x="10" y="16" fill="#ffffff" font-size="11" font-weight="700" letter-spacing="0.5">PROFILE_AUDIT_LOG</text>
    
    <g transform="translate(0, 22)">
      <!-- _id -->
      <rect x="0" y="0" width="55" height="26" fill="#dbeafe" stroke="#7b91b5" />
      <text x="16" y="17" font-size="11" font-family="monospace" text-decoration="underline" font-weight="600" fill="#1e293b">_id</text>
      <!-- user_id -->
      <rect x="55" y="0" width="75" height="26" fill="#fef3c7" stroke="#7b91b5" />
      <text x="63" y="17" font-size="11" font-family="monospace" font-weight="500" fill="#1e293b">user_id</text>
      <!-- action -->
      <rect x="130" y="0" width="75" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="145" y="17" font-size="11" font-family="monospace" fill="#1e293b">action</text>
      <!-- changed_fields[] -->
      <rect x="205" y="0" width="135" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="212" y="17" font-size="11" font-family="monospace" fill="#1e293b">changed_fields[]</text>
      <!-- snapshot -->
      <rect x="340" y="0" width="170" height="26" fill="#ffffff" stroke="#7b91b5" />
      <text x="348" y="17" font-size="11" font-family="monospace" fill="#1e293b">snapshot {bio, skills, ...}</text>
      <!-- timestamp (TTL) -->
      <rect x="510" y="0" width="145" height="26" fill="#fee2e2" stroke="#7b91b5" />
      <text x="518" y="17" font-size="11" font-family="monospace" fill="#991b1b">timestamp (TTL 90d)</text>
    </g>
  </g>

  <!-- Relational Connecting Paths (Orthogonal routing around right margin) -->
  <!-- 1. Audit user_id -> up_user_id (Blue) -->
  <path d="M 125 623 L 125 635 L 820 635 L 820 135 L 140 135 L 140 123" fill="none" stroke="#2563eb" stroke-width="1.5" marker-end="url(#arrow-blue)" />

  <!-- 2. Endorsements endorser_id / endorsed_id -> up_user_id (Purple) -->
  <path d="M 180 523 L 180 535 L 840 535 L 840 145 L 150 145 L 150 123" fill="none" stroke="#7c3aed" stroke-width="1.5" marker-end="url(#arrow-purple)" />

  <!-- 3. Notifications user_id -> up_user_id (Orange) -->
  <path d="M 125 323 L 125 335 L 860 335 L 860 155 L 160 155 L 160 123" fill="none" stroke="#ea580c" stroke-width="1.5" marker-end="url(#arrow-orange)" />

  <!-- 4. Messages sender_id -> up_user_id (Blue) -->
  <path d="M 245 423 L 245 435 L 880 435 L 880 165 L 170 165 L 170 123" fill="none" stroke="#2563eb" stroke-width="1.5" marker-end="url(#arrow-blue)" />

  <!-- 5. Endorsements project_id -> project_context.project_id (Teal) -->
  <path d="M 400 523 L 400 545 L 800 545 L 800 235 L 155 235 L 155 223" fill="none" stroke="#0d9488" stroke-width="1.5" marker-end="url(#arrow-teal)" />

  <!-- 6. Project Context owner_id -> up_user_id (Purple) -->
  <path d="M 255 223 L 255 245 L 780 245 L 780 125 L 180 125 L 180 123" fill="none" stroke="#7c3aed" stroke-width="1.5" marker-end="url(#arrow-purple)" />

  <!-- Legend Box -->
  <g transform="translate(35, 710)">
    <rect x="0" y="0" width="880" height="240" rx="8" fill="#ffffff" stroke="#94a3b8" />
    
    <!-- Legend Swatches -->
    <rect x="25" y="22" width="28" height="18" fill="#dbeafe" stroke="#7b91b5" />
    <text x="65" y="36" font-size="12" fill="#1e293b">Primary key / Unique identifier (<tspan text-decoration="underline">_id</tspan>, underlined)</text>
    
    <rect x="360" y="22" width="28" height="18" fill="#fef3c7" stroke="#7b91b5" />
    <text x="400" y="36" font-size="12" fill="#1e293b">Cross-system reference key (points to referenced entity or PG table)</text>

    <rect x="25" y="52" width="28" height="18" fill="#fee2e2" stroke="#7b91b5" />
    <text x="65" y="66" font-size="12" fill="#991b1b">TTL (Time-To-Live) auto-expiring field</text>

    <rect x="360" y="52" width="28" height="18" fill="#f1f5f9" stroke="#7b91b5" />
    <text x="400" y="66" font-size="12" fill="#1e293b">Dense 384-dimensional vector embedding</text>

    <!-- Rules Heading -->
    <text x="25" y="105" font-size="12" font-weight="700" fill="#0f172a">Constraints, Schema Governance &amp; Index Lifecycle Rules</text>
    
    <!-- Rules Lines -->
    <text x="25" y="130" font-size="11" font-family="monospace" fill="#334155">• SCHEMA VALIDATION: Enforced via MongoDB collMod $jsonSchema on user_portfolios and project_context.</text>
    <text x="25" y="152" font-size="11" font-family="monospace" fill="#334155">• UNIQUE INDEXES: user_portfolios(user_id), project_context(project_id), compound endorsements(endorser_id, endorsed_id, skill).</text>
    <text x="25" y="174" font-size="11" font-family="monospace" fill="#334155">• TTL AUTO-EXPIRY: notifications.created_at (30 days), profile_audit_log.timestamp (90 days).</text>
    <text x="25" y="196" font-size="11" font-family="monospace" fill="#334155">• TEXT SEARCH INDEX: Weighted index on user_portfolios { skills_text: 10, bio: 5, resume_text: 3 } for BM25 lexical ranking.</text>
    <text x="25" y="218" font-size="11" font-family="monospace" fill="#334155">• POLYGLOT INTEGRITY: user_id and project_id are cross-database foreign references linked at application level.</text>
  </g>
</svg>
"""

svg_path = r"c:\Users\soura\Desktop\skillsync_research\docs\SkillSync_MongoDB_Schema.svg"
artifact_svg = r"C:\Users\soura\.gemini\antigravity\brain\2bfe62f0-0b08-4662-bae8-039894df2b9e\SkillSync_MongoDB_Schema.svg"

with open(svg_path, "w", encoding="utf-8") as f:
    f.write(svg_content)

with open(artifact_svg, "w", encoding="utf-8") as f:
    f.write(svg_content)

print("SVG files generated successfully.")
