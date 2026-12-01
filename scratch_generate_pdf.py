import os

# Pure Python Vector PDF Generator for SkillSync MongoDB Schema
# Fully self-contained, no external libraries required.

class SimplePDF:
    def __init__(self, width=850, height=1200):
        self.width = width
        self.height = height
        self.stream = []
        
    def rect(self, x, y, w, h, fill=None, stroke=None, line_width=1):
        # In PDF, origin (0,0) is bottom-left
        pdf_y = self.height - y - h
        s = f"q\n{line_width} w\n"
        if fill:
            r, g, b = fill
            s += f"{r:.3f} {g:.3f} {b:.3f} rg\n"
        if stroke:
            r, g, b = stroke
            s += f"{r:.3f} {g:.3f} {b:.3f} RG\n"
        s += f"{x:.2f} {pdf_y:.2f} {w:.2f} {h:.2f} re\n"
        if fill and stroke:
            s += "B\n"
        elif fill:
            s += "f\n"
        elif stroke:
            s += "S\n"
        s += "Q\n"
        self.stream.append(s)

    def text(self, x, y, text, size=10, font="F1", color=(0.1, 0.1, 0.1), underline=False):
        pdf_y = self.height - y
        r, g, b = color
        safe_text = text.replace("(", "\\(").replace(")", "\\)")
        s = f"q\nBT\n/{font} {size} Tf\n{r:.3f} {g:.3f} {b:.3f} rg\n{x:.2f} {pdf_y:.2f} Td\n({safe_text}) Tj\nET\nQ\n"
        if underline:
            # estimate text length
            w = len(text) * size * 0.55
            s += f"q\n1 w\n{r:.3f} {g:.3f} {b:.3f} RG\n{x:.2f} {pdf_y-2:.2f} m {x+w:.2f} {pdf_y-2:.2f} l S\nQ\n"
        self.stream.append(s)

    def path(self, points, stroke=(0, 0, 0), line_width=1.5, arrow=False):
        s = f"q\n{line_width} w\n"
        r, g, b = stroke
        s += f"{r:.3f} {g:.3f} {b:.3f} RG\n"
        for i, (x, y) in enumerate(points):
            pdf_y = self.height - y
            if i == 0:
                s += f"{x:.2f} {pdf_y:.2f} m\n"
            else:
                s += f"{x:.2f} {pdf_y:.2f} l\n"
        s += "S\n"
        if arrow and len(points) >= 2:
            # draw arrow tip at the end point
            x_end, y_end = points[-1]
            x_prev, y_prev = points[-2]
            pdf_y_end = self.height - y_end
            # arrow pointing towards end
            s += f"{r:.3f} {g:.3f} {b:.3f} rg\n"
            s += f"{x_end:.2f} {pdf_y_end:.2f} m {x_end-4:.2f} {pdf_y_end+6:.2f} l {x_end+4:.2f} {pdf_y_end+6:.2f} l f\n"
        s += "Q\n"
        self.stream.append(s)

    def build(self, output_path):
        content = "".join(self.stream).encode("latin1")
        length = len(content)
        
        objects = []
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.width} {self.height}] /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> /F2 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> >> >> /Contents 4 0 R >>".encode("latin1"))
        objects.append(f"<< /Length {length} >>\nstream\n".encode("latin1") + content + b"\nendstream")
        
        pdf = bytearray()
        pdf.extend(b"%PDF-1.4\n")
        xref = [0]
        
        for i, obj in enumerate(objects, 1):
            xref.append(len(pdf))
            pdf.extend(f"{i} 0 obj\n".encode("latin1"))
            pdf.extend(obj)
            pdf.extend(b"\nendobj\n")
            
        xref_pos = len(pdf)
        pdf.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode("latin1"))
        for pos in xref[1:]:
            pdf.extend(f"{pos:010d} 00000 n \n".encode("latin1"))
            
        pdf.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin1"))
        
        with open(output_path, "wb") as f:
            f.write(pdf)
        print(f"Vector PDF generated at {output_path} ({len(pdf)} bytes)")


pdf = SimplePDF(width=900, height=1250)

# Colors
NAVY = (0.10, 0.17, 0.29)
WHITE = (1.0, 1.0, 1.0)
LIGHT_BLUE = (0.86, 0.92, 0.99)
LIGHT_YELLOW = (1.0, 0.95, 0.78)
LIGHT_GREY = (0.94, 0.96, 0.98)
LIGHT_RED = (0.99, 0.88, 0.88)
BORDER = (0.48, 0.57, 0.71)
DARK_GREY = (0.12, 0.16, 0.23)
BLUE_LINE = (0.15, 0.39, 0.92)
PURPLE_LINE = (0.49, 0.23, 0.93)
TEAL_LINE = (0.05, 0.58, 0.53)
ORANGE_LINE = (0.92, 0.35, 0.05)

# Background
pdf.rect(0, 0, 900, 1250, fill=(0.97, 0.98, 0.99))

# Title
pdf.text(35, 45, "SkillSync -- Document Schema (MongoDB NoSQL, Polyglot Architecture)", size=18, font="F2", color=(0.12, 0.23, 0.54))

def draw_collection(title, y, fields):
    # Header
    pdf.rect(35, y, 175, 22, fill=NAVY)
    pdf.text(42, y + 15, title, size=10, font="F2", color=WHITE)
    
    # Fields
    curr_x = 35
    for name, ftype, width in fields:
        fill_color = WHITE
        if ftype == "pk":
            fill_color = LIGHT_BLUE
        elif ftype == "fk":
            fill_color = LIGHT_YELLOW
        elif ftype == "special":
            fill_color = LIGHT_GREY
        elif ftype == "ttl":
            fill_color = LIGHT_RED
            
        pdf.rect(curr_x, y + 22, width, 26, fill=fill_color, stroke=BORDER, line_width=1)
        
        text_color = DARK_GREY
        if ftype == "ttl":
            text_color = (0.6, 0.1, 0.1)
            
        pdf.text(curr_x + 8, y + 38, name, size=9.5, font="F2" if ftype in ["pk", "fk"] else "F1", color=text_color, underline=(ftype == "pk"))
        curr_x += width

# 1. USER_PORTFOLIOS
draw_collection("USER_PORTFOLIOS", 80, [
    ("_id", "pk", 50),
    ("user_id (UNIQUE)", "fk", 115),
    ("bio", "norm", 55),
    ("resume_text", "norm", 90),
    ("projects[]", "norm", 80),
    ("skills_text[]", "norm", 95),
    ("embedding [384-D Vector]", "special", 160),
    ("updated_at", "norm", 85)
])

# 2. PROJECT_CONTEXT
draw_collection("PROJECT_CONTEXT", 180, [
    ("_id", "pk", 50),
    ("project_id (UNIQUE)", "fk", 125),
    ("owner_id", "fk", 75),
    ("description", "norm", 95),
    ("required_technologies[]", "norm", 155),
    ("team_culture", "norm", 95),
    ("context_embedding [384]", "special", 150)
])

# 3. NOTIFICATIONS
draw_collection("NOTIFICATIONS", 280, [
    ("_id", "pk", 50),
    ("user_id", "fk", 75),
    ("type", "norm", 65),
    ("title", "norm", 75),
    ("body", "norm", 85),
    ("data {role, link}", "norm", 130),
    ("read", "norm", 55),
    ("created_at (TTL 30d)", "ttl", 135)
])

# 4. MESSAGES
draw_collection("MESSAGES", 380, [
    ("_id", "pk", 50),
    ("thread_id [INDEXED]", "norm", 125),
    ("sender_id", "fk", 80),
    ("recipient_id", "fk", 90),
    ("body", "norm", 100),
    ("read", "norm", 55),
    ("created_at", "norm", 85)
])

# 5. ENDORSEMENTS
draw_collection("ENDORSEMENTS", 480, [
    ("_id", "pk", 50),
    ("endorser_id", "fk", 90),
    ("endorsed_id", "fk", 90),
    ("skill", "norm", 75),
    ("project_id", "fk", 80),
    ("comment", "norm", 95),
    ("created_at", "norm", 80)
])

# 6. PROFILE_AUDIT_LOG
draw_collection("PROFILE_AUDIT_LOG", 580, [
    ("_id", "pk", 50),
    ("user_id", "fk", 75),
    ("action", "norm", 70),
    ("changed_fields[]", "norm", 125),
    ("snapshot {bio, skills}", "norm", 145),
    ("timestamp (TTL 90d)", "ttl", 140)
])

# Connecting Arrows
# Audit user_id -> up_user_id (Blue)
pdf.path([(122, 628), (122, 640), (760, 640), (760, 140), (145, 140), (145, 128)], stroke=BLUE_LINE, arrow=True)

# Endorsements endorsed_id -> up_user_id (Purple)
pdf.path([(180, 528), (180, 542), (780, 542), (780, 150), (155, 150), (155, 128)], stroke=PURPLE_LINE, arrow=True)

# Notifications user_id -> up_user_id (Orange)
pdf.path([(122, 328), (122, 345), (800, 345), (800, 160), (165, 160), (165, 128)], stroke=ORANGE_LINE, arrow=True)

# Messages sender_id -> up_user_id (Blue)
pdf.path([(245, 428), (245, 445), (820, 445), (820, 170), (175, 170), (175, 128)], stroke=BLUE_LINE, arrow=True)

# Endorsements project_id -> project_context.project_id (Teal)
pdf.path([(385, 528), (385, 555), (740, 555), (740, 240), (150, 240), (150, 228)], stroke=TEAL_LINE, arrow=True)

# Legend Box
pdf.rect(35, 710, 800, 230, fill=WHITE, stroke=(0.58, 0.64, 0.72), line_width=1)

# Legend items
pdf.rect(60, 730, 28, 16, fill=LIGHT_BLUE, stroke=BORDER)
pdf.text(98, 742, "Primary key / Unique identifier (_id, underlined)", size=10.5, font="F1", color=DARK_GREY)

pdf.rect(370, 730, 28, 16, fill=LIGHT_YELLOW, stroke=BORDER)
pdf.text(408, 742, "Cross-system reference key (points to referenced entity or PG table)", size=10.5, font="F1", color=DARK_GREY)

pdf.rect(60, 760, 28, 16, fill=LIGHT_RED, stroke=BORDER)
pdf.text(98, 772, "TTL (Time-To-Live) auto-expiring attribute", size=10.5, font="F1", color=(0.6, 0.1, 0.1))

pdf.rect(370, 760, 28, 16, fill=LIGHT_GREY, stroke=BORDER)
pdf.text(408, 772, "Dense 384-dimensional vector embedding attribute", size=10.5, font="F1", color=DARK_GREY)

# Rules Header
pdf.text(60, 810, "Constraints, Schema Governance & Index Lifecycle Rules", size=11, font="F2", color=DARK_GREY)

rules = [
    "- SCHEMA VALIDATION: Enforced via MongoDB collMod $jsonSchema on user_portfolios and project_context.",
    "- UNIQUE INDEXES: user_portfolios(user_id), project_context(project_id), compound endorsements(endorser_id, endorsed_id, skill).",
    "- TTL AUTO-EXPIRY: notifications.created_at (30 days), profile_audit_log.timestamp (90 days).",
    "- TEXT SEARCH INDEX: Weighted index on user_portfolios { skills_text: 10, bio: 5, resume_text: 3 } for BM25 lexical ranking.",
    "- POLYGLOT INTEGRITY: user_id and project_id are cross-database foreign references linked at application level."
]

for idx, rule in enumerate(rules):
    pdf.text(60, 835 + (idx * 19), rule, size=9.5, font="F1", color=(0.2, 0.25, 0.35))

# Build files
out_pdf_docs = r"c:\Users\soura\Desktop\skillsync_research\docs\SkillSync_MongoDB_Schema.pdf"
out_pdf_brain = r"C:\Users\soura\.gemini\antigravity\brain\2bfe62f0-0b08-4662-bae8-039894df2b9e\SkillSync_MongoDB_Schema.pdf"

pdf.build(out_pdf_docs)
pdf.build(out_pdf_brain)
