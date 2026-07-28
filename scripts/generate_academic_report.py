from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_BREAK,
    WD_LINE_SPACING,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "documentation"
ASSETS = OUT / "assets"
SHOTS = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)
ASSETS.mkdir(exist_ok=True)

BLUE = "#0D47A1"
MID_BLUE = "#0078FF"
PALE_BLUE = "#EAF2FF"
DARK = "#1A1A2E"
GREY = "#667085"
LIGHT = "#F4F6F8"
GREEN = "#198754"
RED = "#C62828"

FONT_REGULAR = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"


def font(size=24, bold=False):
    path = FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(path, size)


def rounded_box(draw, xy, text, fill=PALE_BLUE, outline=BLUE, text_fill=DARK, size=23):
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=18, fill=fill, outline=outline, width=3)
    lines = []
    max_chars = max(10, int((x2 - x1) / (size * 0.58)))
    for part in text.split("\n"):
        lines.extend(wrap(part, max_chars) or [""])
    line_height = size + 7
    total = len(lines) * line_height
    y = y1 + ((y2 - y1) - total) / 2
    f = font(size, True)
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=f)
        x = x1 + ((x2 - x1) - (bbox[2] - bbox[0])) / 2
        draw.text((x, y), line, fill=text_fill, font=f)
        y += line_height


def arrow(draw, start, end, color=GREY, width=4):
    draw.line([start, end], fill=color, width=width)
    x2, y2 = end
    x1, y1 = start
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    length = 15
    for delta in (2.55, -2.55):
        p = (
            x2 + length * math.cos(angle + delta),
            y2 + length * math.sin(angle + delta),
        )
        draw.line([end, p], fill=color, width=width)


def title_on_canvas(draw, title, subtitle=None):
    draw.text((60, 35), title, fill=DARK, font=font(34, True))
    if subtitle:
        draw.text((60, 82), subtitle, fill=GREY, font=font(18))


def save_architecture():
    img = Image.new("RGB", (1200, 1600), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(
        d,
        "Three-Tier Client–Server Architecture",
        "Named architecture and deployment relationships for AIMEA",
    )

    rounded_box(
        d,
        (300, 130, 900, 260),
        "PATIENT / GENERAL USER\nVISITOR • SYSTEM ADMINISTRATOR\nDesktop or mobile browser",
        "#F8FAFC",
        GREY,
        size=24,
    )
    arrow(d, (600, 260), (600, 350), BLUE, 5)
    d.text((630, 295), "HTTPS", fill=GREY, font=font(20, True))

    d.rounded_rectangle((90, 350, 1110, 600), radius=20, fill="#EAF2FF", outline=BLUE, width=4)
    d.text((125, 380), "TIER 1 — PRESENTATION", fill=BLUE, font=font(27, True))
    rounded_box(d, (140, 445, 480, 555), "Page views\nHTML + Tailwind CSS", "white", BLUE, size=21)
    rounded_box(d, (520, 445, 850, 555), "Browser logic\nVanilla JavaScript", "white", BLUE, size=21)
    rounded_box(d, (890, 445, 1060, 555), "Local UI\nstate", "white", BLUE, size=20)

    arrow(d, (600, 600), (600, 700), GREEN, 5)
    d.text((630, 635), "REST / JSON", fill=GREY, font=font(20, True))

    d.rounded_rectangle((90, 700, 1110, 1020), radius=20, fill="#E8F7EF", outline=GREEN, width=4)
    d.text((125, 730), "TIER 2 — APPLICATION", fill=GREEN, font=font(27, True))
    rounded_box(d, (140, 800, 440, 940), "Node.js + Express\nRoutes and middleware", "white", GREEN, size=21)
    rounded_box(d, (470, 800, 750, 940), "Business services\nAuth • Chat • Maps", "white", GREEN, size=21)
    rounded_box(d, (780, 800, 1060, 940), "Security controls\nValidation • Rate limits", "white", GREEN, size=20)

    arrow(d, (600, 1020), (600, 1120), "#C76B00", 5)
    d.text((630, 1055), "MongoDB driver", fill=GREY, font=font(20, True))

    d.rounded_rectangle((180, 1120, 1020, 1330), radius=20, fill="#FFF4E5", outline="#C76B00", width=4)
    d.text((220, 1150), "TIER 3 — DATA", fill="#9A4E00", font=font(27, True))
    rounded_box(d, (250, 1210, 950, 1300), "MongoDB Atlas\nUsers • Sessions • Settings • Activity • Contacts • Images", "white", "#C76B00", size=21)

    rounded_box(d, (70, 1430, 520, 1550), "OpenAI API\nText and vision assistance", "#F4ECFF", "#7048A8", size=22)
    rounded_box(d, (680, 1430, 1130, 1550), "OpenStreetMap APIs\nGeocoding and hospitals", "#EAF8F8", "#167A7A", size=22)
    arrow(d, (350, 1430), (250, 1020), "#7048A8", 4)
    arrow(d, (850, 1430), (950, 1020), "#167A7A", 4)
    d.text(
        (95, 1360),
        "External cloud services are accessed only through the application tier.",
        fill=GREY,
        font=font(20, True),
    )
    path = ASSETS / "system-architecture.png"
    img.save(path)
    return path


def save_conceptual_framework():
    img = Image.new("RGB", (1500, 920), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(
        d,
        "Conceptual Framework for AIMEA",
        "Input–Process–Output model with adoption, safety and feedback considerations",
    )

    rounded_box(
        d,
        (70, 210, 390, 620),
        "INPUTS\n\nUser credentials\nSymptoms and questions\nInjury images + consent\nLocation coordinates\nEmergency selections\nAdministrative settings",
        "#EAF2FF",
        BLUE,
        size=20,
    )
    rounded_box(
        d,
        (460, 210, 850, 620),
        "SYSTEM PROCESSES\n\nValidation and authorization\nAI text / vision analysis\nHospital-data retrieval\nEmergency event logging\nDatabase persistence\nPrivacy and TTL controls",
        "#E8F7EF",
        GREEN,
        size=20,
    )
    rounded_box(
        d,
        (920, 210, 1430, 620),
        "OUTPUTS AND OUTCOMES\n\nEmergency-oriented guidance\nNearby hospital information\nGhana emergency contacts\nUser and admin dashboards\nFaster information access\nImproved record visibility",
        "#FFF4E5",
        "#C76B00",
        size=20,
    )
    arrow(d, (390, 415), (460, 415), MID_BLUE, 5)
    arrow(d, (850, 415), (920, 415), MID_BLUE, 5)

    rounded_box(
        d,
        (220, 730, 1280, 850),
        "GUIDING FACTORS: perceived usefulness • perceived ease of use • usability • privacy • reliability • medical safety • iterative feedback",
        "#F4ECFF",
        "#7048A8",
        size=19,
    )
    arrow(d, (1170, 730), (1170, 620), "#7048A8", 4)
    arrow(d, (330, 730), (330, 620), "#7048A8", 4)
    d.text(
        (70, 875),
        "Adapted from Systems Theory, the Technology Acceptance Model, Human–Computer Interaction principles and the SDLC.",
        fill=GREY,
        font=font(17),
    )
    path = ASSETS / "chapter-two-conceptual-framework.png"
    img.save(path)
    return path


def save_context():
    img = Image.new("RGB", (1400, 900), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "System Context Diagram", "External entities and principal information flows")
    rounded_box(d, (500, 300, 900, 590), "AIMEA\nAI Medical Emergency\nAssistant", BLUE, BLUE, "white", 30)
    entities = [
        ((70, 170, 360, 330), "Registered User", (360, 250), (500, 370)),
        ((70, 630, 360, 790), "Administrator", (360, 700), (500, 530)),
        ((1040, 120, 1330, 280), "OpenAI Service", (1040, 210), (900, 350)),
        ((1040, 370, 1330, 530), "OpenStreetMap", (1040, 450), (900, 445)),
        ((1040, 650, 1330, 810), "MongoDB Atlas", (1040, 730), (900, 540)),
    ]
    for xy, label, start, end in entities:
        rounded_box(d, xy, label, LIGHT, GREY)
        arrow(d, start, end)
        arrow(d, end, start)
    d.text((105, 350), "Symptoms, images,\nlocation, profile data", fill=GREY, font=font(18))
    d.text((100, 570), "Settings, reports,\nreviews, moderation", fill=GREY, font=font(18))
    path = ASSETS / "context-diagram.png"
    img.save(path)
    return path


def draw_actor(draw, x, y, label):
    draw.ellipse((x - 24, y - 85, x + 24, y - 37), outline=DARK, width=4)
    draw.line((x, y - 37, x, y + 40), fill=DARK, width=4)
    draw.line((x - 48, y - 5, x + 48, y - 5), fill=DARK, width=4)
    draw.line((x, y + 40, x - 42, y + 100), fill=DARK, width=4)
    draw.line((x, y + 40, x + 42, y + 100), fill=DARK, width=4)
    lines = wrap(label, 16)
    for index, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font(19, True))
        draw.text(
            (x - (bbox[2] - bbox[0]) / 2, y + 115 + index * 24),
            line,
            fill=DARK,
            font=font(19, True),
        )


def use_case_ellipse(draw, xy, text, fill="#F8FAFC", outline=BLUE):
    x1, y1, x2, y2 = xy
    draw.ellipse(xy, fill=fill, outline=outline, width=3)
    lines = wrap(text, max(12, int((x2 - x1) / 12)))
    line_height = 21
    y = y1 + ((y2 - y1) - len(lines) * line_height) / 2
    f = font(16, True)
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=f)
        x = x1 + ((x2 - x1) - (bbox[2] - bbox[0])) / 2
        draw.text((x, y), line, fill=DARK, font=f)
        y += line_height


def save_use_case():
    img = Image.new("RGB", (1200, 1700), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "Standard UML Use-Case Diagram", "Actors, system boundary, associations and extension relationship")

    d.rectangle((230, 130, 970, 1610), fill="white", outline=DARK, width=4)
    d.text((260, 155), "AIMEA SYSTEM BOUNDARY", fill=DARK, font=font(24, True))

    draw_actor(d, 95, 420, "Patient / General User")
    draw_actor(d, 95, 1320, "Visitor")
    draw_actor(d, 1100, 500, "System Administrator")

    user_cases = [
        ((285, 240, 590, 335), "Register / Sign In"),
        ((285, 405, 590, 500), "Request AI Guidance"),
        ((285, 570, 590, 665), "Upload Injury Image"),
        ((285, 735, 590, 830), "Find Nearby Hospitals"),
        ((285, 900, 590, 995), "Record Emergency Event"),
        ((285, 1065, 590, 1160), "Manage Profile"),
    ]
    admin_cases = [
        ((650, 240, 930, 335), "Administrator Sign In"),
        ((650, 440, 930, 535), "View Dashboard / Reports"),
        ((650, 640, 930, 735), "Manage Platform Settings"),
        ((650, 840, 930, 935), "Process Contact Messages"),
        ((650, 1040, 930, 1135), "Review / Delete Images"),
        ((650, 1240, 930, 1335), "Monitor System Health"),
    ]
    public_cases = [
        ((285, 1280, 590, 1375), "View Emergency Contacts"),
        ((285, 1450, 590, 1545), "Submit Contact Message"),
    ]
    for xy, label in user_cases + admin_cases + public_cases:
        use_case_ellipse(d, xy, label)

    for xy, _ in user_cases:
        d.line((145, 420, xy[0], (xy[1] + xy[3]) // 2), fill=DARK, width=2)
    for xy, _ in admin_cases:
        d.line((1050, 500, xy[2], (xy[1] + xy[3]) // 2), fill=DARK, width=2)
    for xy, _ in public_cases:
        d.line((145, 1320, xy[0], (xy[1] + xy[3]) // 2), fill=DARK, width=2)

    # UML extension: image upload is optional behaviour during AI guidance.
    d.line((440, 570, 440, 500), fill=GREEN, width=3)
    arrow(d, (440, 570), (440, 500), GREEN, 3)
    d.rectangle((462, 515, 605, 548), fill="white")
    d.text((470, 518), "<<extend>>", fill=GREEN, font=font(17, True))

    path = ASSETS / "use-case-diagram.png"
    img.save(path)
    return path


def save_dfd():
    img = Image.new("RGB", (1400, 1000), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "Level-1 Data Flow Diagram", "Major processes, stores and data movement")
    processes = [
        ((110, 190, 420, 340), "1.0\nAuthentication"),
        ((545, 190, 855, 340), "2.0\nAI Assistance"),
        ((980, 190, 1290, 340), "3.0\nEmergency & Hospital"),
        ((330, 600, 640, 750), "4.0\nContact & Activity"),
        ((760, 600, 1070, 750), "5.0\nAdministration"),
    ]
    for xy, label in processes:
        rounded_box(d, xy, label)
    stores = [
        ((80, 830, 350, 930), "D1 Users & Sessions"),
        ((400, 830, 670, 930), "D2 Activity & Contacts"),
        ((730, 830, 1000, 930), "D3 Uploads"),
        ((1050, 830, 1320, 930), "D4 Platform Settings"),
    ]
    for xy, label in stores:
        rounded_box(d, xy, label, "#FFF8E8", "#9A6700", size=19)
    arrow(d, (265, 340), (215, 830))
    arrow(d, (700, 340), (865, 830))
    arrow(d, (1135, 340), (910, 600))
    arrow(d, (485, 750), (535, 830))
    arrow(d, (915, 750), (1185, 830))
    arrow(d, (420, 265), (545, 265))
    arrow(d, (855, 265), (980, 265))
    arrow(d, (700, 340), (505, 600))
    arrow(d, (1135, 340), (915, 600))
    path = ASSETS / "data-flow-diagram.png"
    img.save(path)
    return path


def save_erd():
    img = Image.new("RGB", (1500, 1150), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "Entity–Relationship Diagram", "MongoDB logical data model")
    entities = {
        "USERS": (70, 160, 400, 430, ["_id (PK)", "email (unique)", "username", "passwordHash", "createdAt"]),
        "USER_SESSIONS": (585, 130, 915, 430, ["_id (PK)", "token (unique)", "email (FK logical)", "username", "createdAt", "expiresAt (TTL)"]),
        "ADMIN_SESSIONS": (1080, 160, 1410, 430, ["_id (PK)", "token (unique)", "createdAt", "expiresAt (TTL)"]),
        "ACTIVITY_LOG": (70, 650, 400, 950, ["_id (PK)", "id", "type", "summary", "meta", "at"]),
        "CONTACT_MESSAGES": (585, 620, 915, 950, ["_id (PK)", "id", "name", "email", "subject", "message", "status", "at"]),
        "CHAT_UPLOADS": (1080, 600, 1410, 950, ["_id (PK)", "email (FK logical)", "message", "mimeType", "image", "size", "at", "expiresAt (TTL)"]),
    }
    for name, (x1, y1, x2, y2, fields) in entities.items():
        d.rounded_rectangle((x1, y1, x2, y2), radius=14, fill="white", outline=BLUE, width=3)
        d.rectangle((x1, y1, x2, y1 + 55), fill=BLUE)
        d.text((x1 + 18, y1 + 13), name, fill="white", font=font(20, True))
        y = y1 + 75
        for field in fields:
            d.text((x1 + 18, y), field, fill=DARK, font=font(18))
            y += 28
    arrow(d, (400, 280), (585, 280))
    d.text((452, 245), "1 : M", fill=GREY, font=font(17, True))
    arrow(d, (400, 350), (1080, 720))
    d.text((700, 470), "user email links uploads and activity", fill=GREY, font=font(17))
    arrow(d, (915, 775), (1080, 775))
    d.text((950, 740), "context", fill=GREY, font=font(16))
    d.text((70, 1035), "The PLATFORM collection is a singleton document containing settings, aggregate counters and start time.", fill=GREY, font=font(18))
    path = ASSETS / "erd.png"
    img.save(path)
    return path


def save_sequence():
    img = Image.new("RGB", (1500, 1050), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "Sequence Diagram: Injury Image Analysis", "Authenticated upload, protected storage and AI response")
    actors = [("User", 130), ("Browser SPA", 430), ("Express API", 750), ("MongoDB", 1050), ("OpenAI", 1350)]
    for name, x in actors:
        rounded_box(d, (x - 95, 130, x + 95, 210), name, PALE_BLUE, BLUE, size=18)
        d.line((x, 210, x, 980), fill="#AAB2BD", width=2)
    steps = [
        (270, 130, 430, "select image + consent"),
        (340, 430, 430, "resize / validate"),
        (410, 430, 750, "POST /api/chat + bearer token"),
        (480, 750, 750, "authorize + validate"),
        (550, 750, 1050, "store Binary + 30-day TTL"),
        (620, 1050, 750, "upload ID"),
        (690, 750, 1350, "prompt + image"),
        (760, 1350, 750, "medical guidance"),
        (830, 750, 430, "JSON response"),
        (900, 430, 130, "render guidance"),
    ]
    for y, x1, x2, label in steps:
        arrow(d, (x1, y), (x2, y), BLUE if x2 >= x1 else GREEN, 3)
        bbox = d.textbbox((0, 0), label, font=font(16))
        d.rectangle((min(x1, x2) + 8, y - 27, min(x1, x2) + 14 + bbox[2], y - 5), fill="white")
        d.text((min(x1, x2) + 12, y - 27), label, fill=DARK, font=font(16))
    path = ASSETS / "sequence-diagram.png"
    img.save(path)
    return path


def flow_shape(draw, xy, text, shape="process", fill="#F8FAFC", outline=BLUE):
    x1, y1, x2, y2 = xy
    if shape == "decision":
        points = [((x1 + x2) // 2, y1), (x2, (y1 + y2) // 2), ((x1 + x2) // 2, y2), (x1, (y1 + y2) // 2)]
        draw.polygon(points, fill=fill, outline=outline)
        draw.line(points + [points[0]], fill=outline, width=4)
    elif shape == "terminal":
        draw.rounded_rectangle(xy, radius=(y2 - y1) // 2, fill=fill, outline=outline, width=4)
    else:
        draw.rounded_rectangle(xy, radius=12, fill=fill, outline=outline, width=4)
    lines = wrap(text, max(12, int((x2 - x1) / 16)))
    text_font = font(21, True)
    line_height = 27
    y = y1 + ((y2 - y1) - len(lines) * line_height) / 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=text_font)
        x = x1 + ((x2 - x1) - (bbox[2] - bbox[0])) / 2
        draw.text((x, y), line, fill=DARK, font=text_font)
        y += line_height


def flow_label(draw, xy, text, color=DARK):
    draw.rectangle((xy[0] - 5, xy[1] - 4, xy[0] + 55, xy[1] + 25), fill="white")
    draw.text(xy, text, fill=color, font=font(18, True))


def save_system_flow():
    img = Image.new("RGB", (1200, 1800), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "AIMEA System Flowchart", "Two clear process flows with explicit Yes and No decisions")

    # Panel A: access and authentication.
    d.rounded_rectangle((35, 115, 1165, 850), radius=16, fill="#FCFCFD", outline="#98A2B3", width=3)
    d.text((65, 140), "A. ACCESS AND AUTHENTICATION FLOW", fill=BLUE, font=font(24, True))
    flow_shape(d, (480, 190, 720, 260), "START", "terminal", "#E8F7EF", GREEN)
    arrow(d, (600, 260), (600, 315), DARK, 4)
    flow_shape(d, (440, 315, 760, 405), "Open AIMEA", fill=PALE_BLUE)
    arrow(d, (600, 405), (600, 455), DARK, 4)
    flow_shape(d, (430, 455, 770, 595), "Protected feature?", "decision", PALE_BLUE, BLUE)

    arrow(d, (430, 525), (300, 525), BLUE, 4)
    flow_label(d, (350, 490), "No", BLUE)
    flow_shape(d, (55, 470, 300, 580), "Show public emergency or contact page", fill=PALE_BLUE)
    arrow(d, (175, 580), (100, 650), BLUE, 4)
    flow_shape(d, (40, 650, 160, 720), "END", "terminal", "#E8F7EF", GREEN)

    arrow(d, (770, 525), (900, 525), GREEN, 4)
    flow_label(d, (800, 490), "Yes", GREEN)
    flow_shape(d, (850, 455, 1130, 595), "Authenticated?", "decision", "#E8F7EF", GREEN)
    arrow(d, (990, 595), (990, 650), GREEN, 4)
    flow_label(d, (1005, 605), "No", GREEN)
    flow_shape(d, (850, 650, 1130, 750), "Register or sign in", fill="#E8F7EF", outline=GREEN)
    arrow(d, (850, 700), (730, 700), GREEN, 4)
    flow_shape(d, (450, 635, 730, 765), "Credentials valid?", "decision", "#E8F7EF", GREEN)
    arrow(d, (590, 765), (590, 790), GREEN, 4)
    flow_label(d, (605, 775), "Yes", GREEN)
    flow_shape(d, (450, 780, 730, 840), "Open selected feature", fill="#E8F7EF", outline=GREEN)
    arrow(d, (450, 700), (400, 700), RED, 4)
    flow_label(d, (405, 665), "No", RED)
    flow_shape(d, (180, 650, 400, 750), "Show error", fill="#FDEDEE", outline=RED)
    arrow(d, (290, 750), (290, 795), RED, 4)
    flow_shape(d, (190, 790, 390, 830), "END", "terminal", "#FDEDEE", RED)
    arrow(d, (1130, 525), (1145, 525), GREEN, 4)
    arrow(d, (1145, 525), (1145, 815), GREEN, 4)
    arrow(d, (1145, 815), (730, 815), GREEN, 4)
    flow_label(d, (1100, 490), "Yes", GREEN)

    # Panel B: medical assistance and emergency escalation.
    d.rounded_rectangle((35, 900, 1165, 1760), radius=16, fill="#FCFCFD", outline="#98A2B3", width=3)
    d.text((65, 925), "B. MEDICAL ASSISTANCE FLOW", fill="#7048A8", font=font(24, True))
    flow_shape(d, (455, 970, 745, 1040), "SELECT SERVICE", "terminal", "#F4ECFF", "#7048A8")
    arrow(d, (600, 1040), (600, 1090), DARK, 4)
    flow_shape(d, (430, 1090, 770, 1230), "AI guidance?", "decision", "#F4ECFF", "#7048A8")

    arrow(d, (430, 1160), (300, 1160), BLUE, 4)
    flow_label(d, (350, 1125), "No", BLUE)
    flow_shape(d, (55, 1105, 300, 1215), "Hospital or emergency information", fill=PALE_BLUE)
    arrow(d, (175, 1215), (175, 1270), BLUE, 4)
    flow_shape(d, (45, 1270, 305, 1400), "Danger signs?", "decision", "#FDEDEE", RED)
    arrow(d, (175, 1400), (175, 1460), RED, 4)
    flow_label(d, (190, 1410), "Yes", RED)
    flow_shape(d, (55, 1460, 295, 1550), "Call 112 or 193", fill="#FDEDEE", outline=RED)
    arrow(d, (305, 1335), (355, 1335), BLUE, 4)
    flow_label(d, (305, 1300), "No", BLUE)
    flow_shape(d, (355, 1285, 575, 1385), "Show facility results", fill=PALE_BLUE)

    arrow(d, (770, 1160), (895, 1160), "#7048A8", 4)
    flow_label(d, (800, 1125), "Yes", "#7048A8")
    flow_shape(d, (850, 1090, 1135, 1230), "Image selected?", "decision", "#F4ECFF", "#7048A8")
    arrow(d, (992, 1230), (992, 1280), "#7048A8", 4)
    flow_label(d, (1008, 1240), "Yes", "#7048A8")
    flow_shape(d, (850, 1280, 1135, 1420), "Consent provided?", "decision", "#F4ECFF", "#7048A8")
    arrow(d, (1135, 1350), (1150, 1350), RED, 4)
    arrow(d, (1150, 1350), (1150, 1500), RED, 4)
    arrow(d, (1150, 1500), (1135, 1500), RED, 4)
    flow_label(d, (1095, 1315), "No", RED)
    flow_shape(d, (930, 1460, 1135, 1545), "Block upload", fill="#FDEDEE", outline=RED)
    arrow(d, (850, 1350), (790, 1350), "#7048A8", 4)
    arrow(d, (790, 1350), (790, 1460), "#7048A8", 4)
    flow_label(d, (805, 1360), "Yes", "#7048A8")
    flow_shape(d, (680, 1460, 900, 1545), "Validate image", fill="#F4ECFF", outline="#7048A8")

    arrow(d, (850, 1160), (735, 1160), "#7048A8", 4)
    arrow(d, (735, 1160), (735, 1410), "#7048A8", 4)
    arrow(d, (735, 1410), (550, 1410), "#7048A8", 4)
    arrow(d, (550, 1410), (550, 1460), "#7048A8", 4)
    flow_label(d, (745, 1170), "No", "#7048A8")
    flow_shape(d, (450, 1460, 650, 1545), "Submit text", fill="#F4ECFF", outline="#7048A8")
    arrow(d, (550, 1545), (550, 1590), "#7048A8", 4)
    arrow(d, (790, 1545), (790, 1590), "#7048A8", 4)
    flow_shape(d, (470, 1590, 870, 1685), "Process request and display guidance", fill="#F4ECFF", outline="#7048A8")
    arrow(d, (670, 1685), (670, 1720), DARK, 4)
    flow_shape(d, (550, 1710, 790, 1745), "END", "terminal", "#E8F7EF", GREEN)
    arrow(d, (1032, 1545), (1032, 1600), RED, 4)
    flow_shape(d, (930, 1590, 1135, 1640), "END", "terminal", "#FDEDEE", RED)
    arrow(d, (175, 1550), (175, 1640), DARK, 4)
    flow_shape(d, (65, 1630, 285, 1680), "END", "terminal", "#E8F7EF", GREEN)
    arrow(d, (465, 1385), (465, 1640), DARK, 4)
    arrow(d, (465, 1640), (285, 1640), DARK, 4)

    path = ASSETS / "system-flowchart.png"
    img.save(path)
    return path


def save_navigation():
    img = Image.new("RGB", (1400, 850), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "Application Navigation Structure", "Public, authenticated and administrative routes")
    rounded_box(d, (510, 130, 890, 260), "AIMEA Web Application\n/", BLUE, BLUE, "white", 26)
    nodes = [
        ((50, 390, 280, 510), "Home\n#home"),
        ((320, 390, 550, 510), "Authentication\n#auth"),
        ((585, 390, 815, 510), "Emergency\n#emergency"),
        ((850, 390, 1080, 510), "Contact\n#contact"),
        ((1120, 390, 1350, 510), "Admin\n/admin"),
    ]
    for xy, label in nodes:
        rounded_box(d, xy, label, LIGHT, GREY, size=20)
        arrow(d, (700, 260), ((xy[0] + xy[2]) // 2, xy[1]))
    rounded_box(d, (260, 660, 530, 790), "AI Chat\n#chat\nAuthenticated", "#E8F7EF", GREEN, size=18)
    rounded_box(d, (650, 660, 920, 790), "User Dashboard\n#dashboard\nAuthenticated", "#E8F7EF", GREEN, size=18)
    rounded_box(d, (1040, 660, 1310, 790), "Admin Dashboard\nAuthorized session", "#FFF4E5", "#C76B00", size=18)
    arrow(d, (435, 510), (395, 660))
    arrow(d, (435, 510), (785, 660))
    arrow(d, (1235, 510), (1175, 660))
    path = ASSETS / "navigation.png"
    img.save(path)
    return path


def save_navigation_screenshot_flow(admin_dashboard_path=None):
    canvas = Image.new("RGB", (1800, 1380), "white")
    d = ImageDraw.Draw(canvas)
    title_on_canvas(
        d,
        "Screenshot-Based Application Navigation Flow",
        "Public, authenticated and administrative paths through the implemented AIMEA interface",
    )

    def screen_card(filename, xy, label, accent=BLUE, source_override=None):
        x1, y1, x2, y2 = xy
        source = Path(source_override) if source_override else SHOTS / filename
        d.rounded_rectangle((x1, y1, x2, y2), radius=16, fill="white", outline=accent, width=4)
        image_area = (x1 + 8, y1 + 8, x2 - 8, y2 - 48)
        if source.exists():
            image = Image.open(source).convert("RGB")
            thumb = ImageOps.fit(
                image,
                (image_area[2] - image_area[0], image_area[3] - image_area[1]),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.18),
            )
            canvas.paste(thumb, (image_area[0], image_area[1]))
        else:
            d.rectangle(image_area, fill="#F2F4F7")
            wireframe_label(d, (image_area[0] + 30, image_area[1] + 50), "Screenshot unavailable", 16)
        d.rectangle((x1 + 2, y2 - 48, x2 - 2, y2 - 2), fill=accent)
        label_font = font(17, True)
        bbox = d.textbbox((0, 0), label, font=label_font)
        d.text(
            (x1 + ((x2 - x1) - (bbox[2] - bbox[0])) / 2, y2 - 38),
            label,
            fill="white",
            font=label_font,
        )
        return ((x1 + x2) // 2, y1), ((x1 + x2) // 2, y2)

    home_top, home_bottom = screen_card("01-home.png", (665, 125, 1135, 410), "HOME / PUBLIC LANDING")

    sign_top, sign_bottom = screen_card("02-sign-in.png", (80, 545, 430, 775), "SIGN IN / REGISTER")
    emergency_top, emergency_bottom = screen_card("03-emergency.png", (505, 545, 855, 775), "EMERGENCY")
    contact_top, contact_bottom = screen_card("04-contact.png", (930, 545, 1280, 775), "CONTACT")
    admin_sign_top, admin_sign_bottom = screen_card("07-admin-sign-in.png", (1355, 545, 1705, 775), "ADMIN SIGN IN", "#C76B00")

    chat_top, _ = screen_card("05-ai-chat.png", (80, 1030, 430, 1260), "AI MEDICAL CHAT", GREEN)
    dashboard_top, _ = screen_card("06-user-dashboard.png", (505, 1030, 855, 1260), "USER DASHBOARD", GREEN)
    admin_dashboard_top, _ = screen_card(
        "08-admin-dashboard.png",
        (1355, 1030, 1705, 1260),
        "ADMIN DASHBOARD",
        "#C76B00",
        source_override=admin_dashboard_path,
    )

    # Public navigation from the home page.
    for target in (sign_top, emergency_top, contact_top, admin_sign_top):
        arrow(d, home_bottom, target, MID_BLUE, 4)

    # Authenticated routes from user sign-in.
    arrow(d, sign_bottom, chat_top, GREEN, 4)
    arrow(d, sign_bottom, dashboard_top, GREEN, 4)
    d.text((112, 920), "Successful user authentication", fill=GREEN, font=font(17, True))

    # Privileged route from admin sign-in.
    arrow(d, admin_sign_bottom, admin_dashboard_top, "#C76B00", 4)
    d.text((1390, 920), "Successful admin authentication", fill="#9A4E00", font=font(17, True))

    # Public links remain available without authentication.
    d.rounded_rectangle((930, 1030, 1280, 1155), radius=14, fill=PALE_BLUE, outline=MID_BLUE, width=3)
    wireframe_label(d, (985, 1055), "PUBLIC ACCESS", 20, True, MID_BLUE)
    wireframe_label(d, (960, 1095), "Home • Emergency • Contact", 16)
    arrow(d, emergency_bottom, (1050, 1030), MID_BLUE, 3)
    arrow(d, contact_bottom, (1160, 1030), MID_BLUE, 3)

    d.text(
        (80, 1320),
        "Flow key: blue = public navigation  •  green = authenticated user flow  •  amber = administrator flow",
        fill=GREY,
        font=font(18),
    )
    path = ASSETS / "navigation-screenshot-flow.png"
    canvas.save(path)
    return path


def wireframe_label(draw, xy, text, size=17, bold=False, color=DARK):
    draw.text(xy, text, fill=color, font=font(size, bold))


def wireframe_field(draw, xy, label, placeholder):
    x1, y1, x2, y2 = xy
    wireframe_label(draw, (x1, y1 - 28), label, 16, True)
    draw.rounded_rectangle((x1, y1, x2, y2), radius=10, fill="white", outline="#98A2B3", width=2)
    wireframe_label(draw, (x1 + 16, y1 + 15), placeholder, 15, False, "#98A2B3")


def save_input_wireframe():
    img = Image.new("RGB", (1400, 920), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "Input Design Wireframe Samples", "Account input and medical-assistance input prepared before implementation")
    d.rounded_rectangle((70, 125, 1330, 850), radius=22, fill="#F8FAFC", outline="#667085", width=3)
    d.rectangle((70, 125, 1330, 195), fill="#E4E7EC")
    wireframe_label(d, (105, 145), "AIMEA", 24, True)
    wireframe_label(d, (940, 150), "Home     AI Chat     Emergency     Dashboard", 16)

    wireframe_label(d, (120, 240), "Account and Contact Details", 23, True)
    wireframe_field(d, (120, 310, 590, 370), "Full Name / Username", "Enter your name")
    wireframe_field(d, (120, 430, 590, 490), "Email Address", "you@example.com")
    wireframe_field(d, (120, 550, 590, 610), "Password", "••••••••")
    d.rounded_rectangle((120, 670, 590, 730), radius=12, fill=MID_BLUE, outline=MID_BLUE)
    wireframe_label(d, (270, 686), "SUBMIT DETAILS", 17, True, "white")

    d.line((700, 235, 700, 785), fill="#D0D5DD", width=3)
    wireframe_label(d, (760, 240), "Medical Assistance Input", 23, True)
    wireframe_field(d, (760, 310, 1260, 460), "Symptoms or Injury Description", "Describe what happened, symptoms and duration...")
    d.rounded_rectangle((760, 520, 1260, 625), radius=12, fill="white", outline="#98A2B3", width=2)
    d.rectangle((785, 545, 850, 600), fill="#E4E7EC", outline="#98A2B3")
    wireframe_label(d, (875, 555), "Upload injury photo", 17, True)
    wireframe_label(d, (875, 582), "JPG, PNG, WebP or GIF", 14, False, GREY)
    d.rectangle((760, 660, 785, 685), fill="white", outline="#667085", width=2)
    wireframe_label(d, (800, 660), "I consent to secure temporary storage and admin review.", 15)
    d.rounded_rectangle((760, 720, 1260, 780), radius=12, fill=MID_BLUE, outline=MID_BLUE)
    wireframe_label(d, (940, 736), "SEND FOR ANALYSIS", 17, True, "white")

    path = ASSETS / "input-design-wireframe.png"
    img.save(path)
    return path


def save_output_wireframe():
    img = Image.new("RGB", (1400, 920), "white")
    d = ImageDraw.Draw(img)
    title_on_canvas(d, "Output Design Wireframe Sample", "Dashboard, AI guidance and hospital outputs prepared before implementation")
    d.rounded_rectangle((70, 125, 1330, 850), radius=22, fill="#F8FAFC", outline="#667085", width=3)
    d.rectangle((70, 125, 1330, 205), fill=BLUE)
    wireframe_label(d, (105, 148), "AIMEA DASHBOARD", 25, True, "white")
    wireframe_label(d, (1030, 155), "Refresh     Logout", 16, False, "white")

    metrics = [
        (105, 245, 365, 350, "AI Sessions", "47"),
        (395, 245, 655, 350, "Hospital Searches", "14"),
        (685, 245, 945, 350, "Emergency Events", "3"),
        (975, 245, 1235, 350, "Messages", "8"),
    ]
    for x1, y1, x2, y2, label, value in metrics:
        d.rounded_rectangle((x1, y1, x2, y2), radius=15, fill="white", outline="#D0D5DD", width=2)
        wireframe_label(d, (x1 + 20, y1 + 18), value, 28, True, MID_BLUE)
        wireframe_label(d, (x1 + 20, y1 + 65), label, 15, False, GREY)

    d.rounded_rectangle((105, 395, 830, 790), radius=16, fill="white", outline="#D0D5DD", width=2)
    wireframe_label(d, (135, 420), "AI Guidance Output", 21, True)
    d.rounded_rectangle((135, 470, 800, 610), radius=12, fill=PALE_BLUE, outline="#B2CCFF", width=2)
    wireframe_label(d, (160, 492), "Urgency: Seek professional medical attention", 17, True, RED)
    wireframe_label(d, (160, 530), "1. Keep the injured area clean and protected.", 16)
    wireframe_label(d, (160, 565), "2. Call 112 or 193 if danger signs are present.", 16)
    d.line((135, 650, 800, 650), fill="#D0D5DD", width=2)
    wireframe_label(d, (135, 675), "Recent activity and notifications", 17, True)
    for y in (720, 755):
        d.ellipse((140, y, 152, y + 12), fill=MID_BLUE)
        d.line((170, y + 6, 600, y + 6), fill="#98A2B3", width=3)

    d.rounded_rectangle((865, 395, 1235, 790), radius=16, fill="white", outline="#D0D5DD", width=2)
    wireframe_label(d, (895, 420), "Nearby Hospitals", 21, True)
    for i, y in enumerate((480, 580, 680), 1):
        d.rounded_rectangle((895, y, 1205, y + 78), radius=10, fill="#F9FAFB", outline="#D0D5DD")
        wireframe_label(d, (915, y + 12), f"Hospital {i}", 16, True)
        wireframe_label(d, (915, y + 40), f"{i * 1.4:.1f} km away", 14, False, GREY)
        d.rounded_rectangle((1125, y + 22, 1185, y + 55), radius=8, fill=MID_BLUE)
        wireframe_label(d, (1138, y + 28), "MAP", 12, True, "white")

    path = ASSETS / "output-design-wireframe.png"
    img.save(path)
    return path


def sanitize_admin_screenshot():
    source = SHOTS / "08-admin-dashboard.png"
    target = ASSETS / "08-admin-dashboard-redacted.png"
    if not source.exists():
        return None
    img = Image.open(source).convert("RGB")
    w, h = img.size
    # Redact the medical photograph and uploader identity while retaining the gallery layout.
    photo = (int(w * 0.095), int(h * 0.62), int(w * 0.36), int(h * 0.75))
    region = img.crop(photo).filter(ImageFilter.GaussianBlur(radius=22))
    img.paste(region, photo)
    draw = ImageDraw.Draw(img)
    draw.rectangle((int(w * 0.10), int(h * 0.748), int(w * 0.34), int(h * 0.78)), fill="#E5E7EB")
    draw.text((int(w * 0.13), int(h * 0.67)), "MEDICAL IMAGE REDACTED", fill="#344054", font=font(max(12, int(w / 70)), True))
    img.save(target)
    return target


ARCH = save_architecture()
CONCEPTUAL_FRAMEWORK = save_conceptual_framework()
CONTEXT = save_context()
USE_CASE = save_use_case()
DFD = save_dfd()
ERD = save_erd()
SEQUENCE = save_sequence()
SYSTEM_FLOW = save_system_flow()
NAV = save_navigation()
INPUT_WIREFRAME = save_input_wireframe()
OUTPUT_WIREFRAME = save_output_wireframe()
ADMIN_REDACTED = sanitize_admin_screenshot()
NAV_SCREEN_FLOW = save_navigation_screenshot_flow(ADMIN_REDACTED)


doc = Document()
section = doc.sections[0]
section.page_width = Cm(21.0)
section.page_height = Cm(29.7)
section.top_margin = Inches(2)
section.bottom_margin = Inches(2)
section.left_margin = Inches(2)
section.right_margin = Inches(2)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Times New Roman"
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.font.size = Pt(12)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(6)

for style_name, size, color, before, after in [
    ("Title", 18, DARK, 0, 12),
    ("Heading 1", 16, BLUE, 16, 8),
    ("Heading 2", 14, DARK, 12, 6),
    ("Heading 3", 12, DARK, 10, 4),
]:
    s = styles[style_name]
    s.font.name = "Times New Roman"
    s._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    s.font.size = Pt(size)
    s.font.bold = True
    s.font.color.rgb = RGBColor.from_string(color.replace("#", ""))
    s.paragraph_format.space_before = Pt(before)
    s.paragraph_format.space_after = Pt(after)
    s.paragraph_format.keep_with_next = True

if "Caption" not in styles:
    styles.add_style("Caption", WD_STYLE_TYPE.PARAGRAPH)
caption_style = styles["Caption"]
caption_style.font.name = "Times New Roman"
caption_style.font.size = Pt(10)
caption_style.font.italic = True
caption_style.font.color.rgb = RGBColor(80, 80, 80)
caption_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
caption_style.paragraph_format.space_after = Pt(10)

if "Table Caption" not in styles:
    styles.add_style("Table Caption", WD_STYLE_TYPE.PARAGRAPH)
table_caption_style = styles["Table Caption"]
table_caption_style.font.name = "Times New Roman"
table_caption_style.font.size = Pt(11)
table_caption_style.font.bold = True
table_caption_style.font.color.rgb = RGBColor(0, 0, 0)
table_caption_style.paragraph_format.space_before = Pt(8)
table_caption_style.paragraph_format.space_after = Pt(4)
table_caption_style.paragraph_format.keep_with_next = True

bookmark_counter = 0


def add_field(paragraph, instruction):
    run = paragraph.add_run()
    fld_char = OxmlElement("w:fldChar")
    fld_char.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_char, instr, fld_sep, fld_end])


def add_bookmark(paragraph, name):
    global bookmark_counter
    bookmark_counter += 1
    bookmark_start = OxmlElement("w:bookmarkStart")
    bookmark_start.set(qn("w:id"), str(bookmark_counter))
    bookmark_start.set(qn("w:name"), name)
    bookmark_end = OxmlElement("w:bookmarkEnd")
    bookmark_end.set(qn("w:id"), str(bookmark_counter))
    paragraph._p.insert(0, bookmark_start)
    paragraph._p.append(bookmark_end)


def add_list_entry(text, bookmark):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.tab_stops.add_tab_stop(
        Cm(10.5),
        WD_TAB_ALIGNMENT.RIGHT,
        WD_TAB_LEADER.DOTS,
    )
    p.add_run(text)
    p.add_run("\t")
    add_field(p, f"PAGEREF {bookmark} \\h")


def set_section_layout(current_section):
    current_section.page_width = Cm(21.0)
    current_section.page_height = Cm(29.7)
    current_section.top_margin = Inches(2)
    current_section.bottom_margin = Inches(2)
    current_section.left_margin = Inches(2)
    current_section.right_margin = Inches(2)


def set_page_numbering(current_section, number_format="decimal", start=1):
    sect_pr = current_section._sectPr
    page_number_type = sect_pr.find(qn("w:pgNumType"))
    if page_number_type is None:
        page_number_type = OxmlElement("w:pgNumType")
        sect_pr.append(page_number_type)
    page_number_type.set(qn("w:fmt"), number_format)
    page_number_type.set(qn("w:start"), str(start))


def configure_header_footer(current_section, header_text, number_format="decimal", start=1):
    current_section.header.is_linked_to_previous = False
    current_section.footer.is_linked_to_previous = False
    header = current_section.header.paragraphs[0]
    header.clear()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run(header_text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(100, 100, 100)

    footer = current_section.footer.paragraphs[0]
    footer.clear()
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Page ")
    add_field(footer, "PAGE")
    set_page_numbering(current_section, number_format, start)


def add_front_heading(text):
    p = doc.add_paragraph()
    p_pr = p._p.get_or_add_pPr()
    outline_level = OxmlElement("w:outlineLvl")
    outline_level.set(qn("w:val"), "0")
    p_pr.append(outline_level)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(36)
    p.paragraph_format.space_after = Pt(18)
    run = p.add_run(text.upper())
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(16)
    return p


settings_element = doc.settings._element
update_fields = settings_element.find(qn("w:updateFields"))
if update_fields is None:
    update_fields = OxmlElement("w:updateFields")
    settings_element.append(update_fields)
update_fields.set(qn("w:val"), "true")

section.header.paragraphs[0].clear()
section.footer.paragraphs[0].clear()
set_page_numbering(section, "decimal", 1)


def add_para(text, bold_lead=None):
    p = doc.add_paragraph()
    if bold_lead and text.startswith(bold_lead):
        p.add_run(bold_lead).bold = True
        p.add_run(text[len(bold_lead):])
    else:
        p.add_run(text)
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.add_run(text)
    p.paragraph_format.line_spacing = 1.5
    return p


def number_item(text):
    p = doc.add_paragraph(style="List Number")
    p.add_run(text)
    p.paragraph_format.line_spacing = 1.5
    return p


def add_labelled_items(items, labels):
    for label, text in zip(labels, items):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.25)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.5
        p.add_run(f"{label}   ").bold = True
        p.add_run(text)


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False, color=None, size=10):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(str(text))
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


table_counter = 0
figure_counter = 0


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    existing = tbl_pr.find(qn("w:tblBorders"))
    if existing is not None:
        tbl_pr.remove(existing)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "8")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "000000")
        borders.append(element)
    for edge in ("left", "right", "insideV", "insideH"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    tbl_pr.append(borders)


def set_cell_bottom_border(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = tc_pr.first_child_found_in("w:tcBorders")
    if tc_borders is None:
        tc_borders = OxmlElement("w:tcBorders")
        tc_pr.append(tc_borders)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), "000000")
    tc_borders.append(bottom)


def add_paragraph_top_border(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    top = OxmlElement("w:top")
    top.set(qn("w:val"), "single")
    top.set(qn("w:sz"), "8")
    top.set(qn("w:space"), "6")
    top.set(qn("w:color"), "000000")
    p_bdr.append(top)
    p_pr.append(p_bdr)


def add_table(headers, rows, widths=None, font_size=9, title="Table", source="AIMEA system design and implementation (2026)"):
    global table_counter
    table_counter += 1

    title_paragraph = doc.add_paragraph(style="Table Caption")
    title_paragraph.paragraph_format.keep_with_next = True
    title_paragraph.paragraph_format.space_before = Pt(8)
    title_paragraph.paragraph_format.space_after = Pt(4)
    title_run = title_paragraph.add_run(f"Table {table_counter}: {title}")
    title_run.bold = True
    title_run.font.name = "Times New Roman"
    title_run.font.size = Pt(11)
    add_bookmark(title_paragraph, f"Table{table_counter}")

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Normal Table"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_table_borders(table)
    for i, header_text in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], header_text, True, None, font_size)
        table.rows[0].cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_bottom_border(table.rows[0].cells[i])
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value, False, None, font_size)
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        tbl_header = OxmlElement("w:tblHeader")
        if row is table.rows[0]:
            tbl_header.set(qn("w:val"), "true")
            tr_pr.append(tbl_header)
    if widths:
        width_scale = min(1.0, 10.5 / sum(widths))
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width * width_scale)

    source_paragraph = doc.add_paragraph()
    source_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    source_paragraph.paragraph_format.keep_with_next = False
    source_paragraph.paragraph_format.space_before = Pt(8)
    source_paragraph.paragraph_format.space_after = Pt(10)
    add_paragraph_top_border(source_paragraph)
    source_run = source_paragraph.add_run(f"Source: {source}")
    source_run.font.name = "Times New Roman"
    source_run.font.size = Pt(10)
    return table


def add_figure(path, caption, max_width=10.5, max_height=18.0):
    global figure_counter
    path = Path(path)
    if not path.exists():
        return
    figure_counter += 1
    with Image.open(path) as img:
        w, h = img.size
    scale = min(max_width / w, max_height / h)
    width_cm = w * scale
    height_cm = h * scale
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm), height=Cm(height_cm))
    c = doc.add_paragraph(caption, style="Caption")
    c.paragraph_format.keep_with_next = False
    add_bookmark(c, f"Figure{figure_counter}")


def chapter_title(chapter, title):
    p = doc.add_paragraph()
    p_pr = p._p.get_or_add_pPr()
    outline_level = OxmlElement("w:outlineLvl")
    outline_level.set(qn("w:val"), "0")
    p_pr.append(outline_level)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(60)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(f"CHAPTER {chapter}")
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(18)
    r.font.color.rgb = RGBColor.from_string("0D47A1")
    r.add_break()
    r2 = p.add_run(title)
    r2.bold = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(16)
    doc.add_paragraph()


# Title page
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(55)
r = p.add_run("DESIGN AND IMPLEMENTATION OF AIMEA:\nAN AI MEDICAL EMERGENCY ASSISTANT")
r.bold = True
r.font.name = "Times New Roman"
r.font.size = Pt(18)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(45)
p.add_run("BY").bold = True
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("[STUDENT NAME]\n[INDEX NUMBER]")
r.bold = True
r.font.size = Pt(14)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(50)
p.add_run(
    "A PROJECT REPORT SUBMITTED TO THE DEPARTMENT OF [DEPARTMENT],\n"
    "[INSTITUTION NAME], IN PARTIAL FULFILMENT OF THE REQUIREMENTS\n"
    "FOR THE AWARD OF [PROGRAMME OR DEGREE]"
).bold = True
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(55)
p.add_run("JULY 2026").bold = True

front_section = doc.add_section(WD_SECTION.NEW_PAGE)
set_section_layout(front_section)
configure_header_footer(front_section, "AIMEA — ACADEMIC PROJECT REPORT", "lowerRoman", 1)

add_front_heading("Declaration")
add_para(
    "I hereby declare that this project report is the result of my own original work and that, except for references to the work of other researchers and organizations which have been duly acknowledged, no part of this report has been submitted to this or any other institution for the award of a degree, diploma or certificate."
)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(45)
p.add_run("Student’s Name: ").bold = True
p.add_run("[STUDENT NAME]")
p = doc.add_paragraph()
p.add_run("Signature: ").bold = True
p.add_run("____________________________")
p.add_run("        Date: ").bold = True
p.add_run("____________________________")
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(35)
p.add_run("Supervisor’s Declaration").bold = True
add_para(
    "I certify that this project was supervised in accordance with the guidelines for project work of [INSTITUTION NAME]."
)
p = doc.add_paragraph()
p.add_run("Supervisor’s Name: ").bold = True
p.add_run("[SUPERVISOR’S NAME]")
p = doc.add_paragraph()
p.add_run("Signature: ").bold = True
p.add_run("____________________________")
p.add_run("        Date: ").bold = True
p.add_run("____________________________")

doc.add_page_break()
add_front_heading("Dedication")
add_para(
    "This work is dedicated to individuals, families and emergency-care professionals whose daily experiences demonstrate the importance of timely, understandable and responsible access to health and emergency information."
)

doc.add_page_break()
add_front_heading("Acknowledgements")
add_para(
    "I express my sincere gratitude to my project supervisor for the guidance, critical review and encouragement provided throughout this study. I also appreciate the lecturers of [DEPARTMENT OR INSTITUTION] whose teaching established the technical and research foundation required for the project."
)
add_para(
    "My appreciation further goes to colleagues, friends and family members who provided support and constructive observations during the design and documentation of the application. I acknowledge the maintainers of the open-source tools and public technical documentation used in the project, including Node.js, Express, MongoDB and OpenStreetMap, as well as the providers of the external services integrated into the prototype."
)
add_para(
    "Finally, I acknowledge healthcare and emergency-service professionals whose work informed the safety-conscious scope of AIMEA. Any errors or omissions that remain are my responsibility."
)

doc.add_page_break()
add_front_heading("Abstract")
add_para(
    "Access to timely emergency information can be difficult when users must consult separate symptom resources, maps, telephone directories and communication channels. This study designed and implemented AIMEA, a responsive web application that integrates preliminary artificial intelligence guidance, consent-based injury-image support, Ghana emergency contacts, nearby-hospital discovery, authenticated user services and administrative monitoring. An iterative prototyping methodology guided requirements analysis, architecture design, implementation and testing. The system uses a browser interface, Node.js and Express application services, MongoDB storage, OpenAI models and OpenStreetMap APIs. Security controls include password hashing, expiring sessions, rate limiting, protected administrator routes, explicit image consent and automatic record expiry. Functional testing verified authentication, chat, image processing, hospital lookup, contact handling and administration. The prototype successfully combines these functions in one interface. However, it does not provide diagnosis, ambulance dispatch or verified hospital capacity. Clinical validation, formal usability testing, institutional integration and production security assessment remain necessary before deployment."
)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(12)
r = p.add_run("Keywords: ")
r.bold = True
p.add_run("artificial intelligence, emergency information, web application, medical assistant, MongoDB, Ghana, decision support")

doc.add_page_break()
add_front_heading("Table of Contents")
p = doc.add_paragraph()
add_field(p, r'TOC \o "1-3" \h \z \u')

doc.add_page_break()
add_front_heading("List of Tables")
table_list_entries = [
    "Table 1: Comparison of Existing and Proposed Systems",
    "Table 2: Functional Requirements",
    "Table 3: Non-Functional Requirements",
    "Table 4: MongoDB Collection Design",
    "Table 5: Tools and Technologies Used",
    "Table 6: System Test Results",
    "Table 7: Internal Usability Feedback",
    "Table 8: System Screenshot Inventory",
    "Table 9: Detailed Appendix Test Cases",
    "Table 10: Selected REST API Endpoints",
    "Table 11: Database Collection and Retention Summary",
    "Table 12: Indicative Project Schedule",
]
for index, entry in enumerate(table_list_entries, 1):
    add_list_entry(entry, f"Table{index}")

doc.add_page_break()
add_front_heading("List of Figures")
figure_list_entries = [
    "Figure 2.1: Conceptual framework guiding the design of AIMEA",
    "Figure 3.1: Three-Tier Client–Server Architecture adopted for AIMEA",
    "Figure 3.2: Context diagram showing AIMEA and its external entities",
    "Figure 3.3: Standard UML use-case diagram for AIMEA",
    "Figure 3.4: Level-1 data-flow diagram",
    "Figure 3.5: Logical entity–relationship diagram",
    "Figure 3.6: Sequence diagram for injury-image analysis",
    "Figure 3.7: System flowchart showing processes and decision branches",
    "Figure 3.8: Screenshot-based application navigation structure",
    "Figure 3.9: AIMEA input-design wireframe samples",
    "Figure 3.10: AIMEA output-design wireframe sample",
    "Figure 4.1: AIMEA home page and primary emergency actions",
    "Figure 4.2: User sign-in and account-creation interface",
    "Figure 4.3: Emergency centre and hospital controls",
    "Figure 4.4: Ghana-localized contact and support interface",
    "Figure 4.5: Authenticated AI chat and image-upload control",
    "Figure 4.6: Authenticated user dashboard",
    "Figure 4.7: Administrator sign-in page",
    "Figure 4.8: Administrator dashboard with sensitive content redacted",
]
for index, entry in enumerate(figure_list_entries, 1):
    add_list_entry(entry, f"Figure{index}")

doc.add_page_break()
add_front_heading("List of Abbreviations")
abbreviations = [
    ("AI", "Artificial Intelligence"),
    ("AIMEA", "AI Medical Emergency Assistant"),
    ("API", "Application Programming Interface"),
    ("BSON", "Binary JSON"),
    ("CSS", "Cascading Style Sheets"),
    ("DBMS", "Database Management System"),
    ("DFD", "Data Flow Diagram"),
    ("ERD", "Entity–Relationship Diagram"),
    ("HCI", "Human–Computer Interaction"),
    ("HTML", "HyperText Markup Language"),
    ("HTTP", "Hypertext Transfer Protocol"),
    ("MVC", "Model–View–Controller"),
    ("NAS", "National Ambulance Service"),
    ("REST", "Representational State Transfer"),
    ("SDLC", "Software Development Life Cycle"),
    ("SPA", "Single-Page Application"),
    ("TTL", "Time to Live"),
    ("UI", "User Interface"),
    ("UML", "Unified Modeling Language"),
    ("URL", "Uniform Resource Locator"),
]
for abbreviation, meaning in abbreviations:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1.5)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(f"{abbreviation:<10}")
    r.bold = True
    p.add_run(f"    {meaning}")

main_section = doc.add_section(WD_SECTION.NEW_PAGE)
set_section_layout(main_section)
configure_header_footer(
    main_section,
    "AIMEA — SYSTEM ANALYSIS, DESIGN AND IMPLEMENTATION",
    "decimal",
    1,
)

chapter_title("ONE", "INTRODUCTION")

doc.add_heading("1.1 Background to the Study", level=1)
add_para(
    "Information and communication technologies increasingly support the delivery, coordination and management of health services. Web and mobile applications can make educational material, service directories and communication tools available beyond the physical boundaries of a healthcare institution. The World Health Organization’s global strategy on digital health emphasizes the potential of appropriate digital technologies to improve access, efficiency and person-centred services while requiring sound governance and evidence (World Health Organization, 2021b)."
)
add_para(
    "Medical emergencies create a particularly demanding information environment. A person experiencing or witnessing an injury or sudden illness may need to identify warning signs, locate an appropriate facility and contact an authorized emergency service within a short period. In Ghana, emergency support includes the general 112 service and specialized numbers for ambulance, fire and police response. These official services remain the appropriate channel for urgent assistance; however, users may still need a clear digital interface that brings relevant contact and location information together."
)
add_para(
    "Public symptom checkers, conversational assistants and mapping services demonstrate how software can support preliminary information seeking. Nevertheless, these services are commonly separate. A symptom tool may not show nearby Ghanaian facilities, while a mapping platform does not explain first-aid precautions, maintain a consented injury-image workflow or provide an institution-controlled activity dashboard. Moving between unrelated systems can increase effort and may create inconsistent user experiences."
)
add_para(
    "Artificial intelligence extends the ability of an application to process natural-language questions and, where supported, visible image information. Such technology may help present general guidance in accessible language, but it also introduces risks of incorrect, incomplete or overconfident responses. Ethical AI for health therefore requires transparency, safety, accountability, privacy and continued human oversight (World Health Organization, 2021a). An emergency-oriented application must communicate these boundaries and direct dangerous cases to professionals rather than present itself as a diagnostic or dispatch system."
)
add_para(
    "AIMEA was proposed within this context as a responsive web-based medical emergency information and decision-support prototype. The system combines authenticated user access, AI-assisted text and image interaction, Ghana emergency contacts, geolocation-based hospital discovery, contact messaging and an administrator dashboard. Information-system principles are applied to coordinate users, processes, data and external services, while privacy controls govern sensitive records. The project demonstrates how application software can integrate these functions within one interface without replacing qualified medical judgment or authorized emergency response."
)

doc.add_heading("1.2 Problem Statement", level=1)
add_para(
    "Individuals seeking preliminary emergency information often depend on fragmented sources. They may search the web for symptoms, open a separate map to locate a hospital, search again for an emergency number and use an unrelated channel to communicate with support personnel. This fragmented workflow creates unnecessary navigation, inconsistent presentation and difficulty accessing the most relevant information quickly, especially on a mobile device or during a stressful situation."
)
add_para(
    "General-purpose digital tools also leave operational and record-management gaps. They may not provide Ghana-specific emergency contacts, a unified user account, explicit consent and retention controls for injury images, or an administrator view of platform activity and enquiries. Without centralized processing, application administrators cannot easily monitor service readiness, review consented uploads, manage settings or maintain consistent digital records. Uncontrolled manual handling of records can further cause duplication, weak reporting, prolonged retention and unauthorized exposure."
)
add_para(
    "The problem addressed by this study is therefore the absence, within the project context, of a unified Ghana-oriented web application that combines preliminary AI-supported emergency guidance, location-based facility discovery, protected digital records and administrative oversight. The proposed solution must remain simple to use, responsive across devices and explicit about its safety limitations. It must also avoid misleading users into believing that an AI response or recorded application event constitutes medical diagnosis, ambulance dispatch or confirmation of facility availability."
)

doc.add_heading("1.3 Aim of the Study", level=1)
add_para(
    "The aim of this study is to design and implement a responsive web application for providing AI-assisted preliminary medical emergency information, nearby-hospital discovery, Ghana emergency contacts and secure administrative oversight."
)

doc.add_heading("1.4 Specific Objectives", level=1)
objectives = [
    "To examine the limitations of fragmented and manual approaches to accessing preliminary emergency information and managing related application records.",
    "To determine the functional, non-functional, privacy and safety requirements needed for AIMEA.",
    "To design a three-tier client–server architecture, database, process flow and user interface for AIMEA.",
    "To implement AIMEA with secure authentication, AI assistance, Ghana emergency information, hospital discovery and administrative monitoring.",
    "To test AIMEA and evaluate its compliance with the specified functional and usability requirements.",
]
add_labelled_items(objectives, ["i.", "ii.", "iii.", "iv.", "v."])

doc.add_heading("1.5 Research Questions", level=1)
research_questions = [
    "What limitations affect existing fragmented approaches to accessing preliminary emergency information and managing related records?",
    "What functional, non-functional, privacy and safety requirements are needed for AIMEA?",
    "How can a three-tier client–server architecture, database, process flow and user interface be designed for AIMEA?",
    "How can AIMEA be implemented with secure authentication, AI assistance, Ghana emergency information, hospital discovery and administrative monitoring?",
    "To what extent does testing show that AIMEA complies with its specified functional and usability requirements?",
]
add_labelled_items(research_questions, ["1.", "2.", "3.", "4.", "5."])

doc.add_heading("1.6 Significance of the Study", level=1)
add_para(
    "Users and the general public may benefit from a single responsive interface for preliminary guidance, emergency contact information and nearby-facility discovery. The system reduces the need to navigate several unrelated services and presents explicit warnings that urgent cases require professional assistance."
)
add_para(
    "Administrators and potential institutional managers may benefit from centralized contact records, operational indicators, feature settings, activity summaries and controlled review of consented injury images. These functions demonstrate how digital records and automation can improve visibility compared with unstructured or purely manual handling."
)
add_para(
    "Students and software developers may use the project as a practical case study in full-stack web development, database design, authentication, API integration, responsive interfaces and privacy-conscious image management. It illustrates both the opportunities and limitations of integrating generative AI into a safety-sensitive application."
)
add_para(
    "Researchers and educational institutions may benefit from the documented requirements, architecture, implementation and test evidence. The work provides a foundation for future usability studies, clinical-safety evaluation, localization research and institutional emergency-service integration."
)

doc.add_heading("1.7 Scope of the Study", level=1)
add_para(
    "The study covers the analysis, design and prototype implementation of AIMEA as a web application. Its intended categories of users are members of the public with registered user accounts and authorized platform administrators. The application is geographically localized to Ghana through its emergency contact information, while facility discovery depends on the user’s browser location and available OpenStreetMap data."
)
add_para(
    "The implemented modules comprise public information pages; user registration, sign-in and profile management; AI text chat; optional consent-based injury-image upload; emergency contacts and symptom selections; location detection and nearby-hospital search; contact messaging; a user dashboard; and a separate administrator portal. Administrative functions include overview statistics, health and activity displays, contact processing, maintenance and feature settings, and protected image listing, viewing and deletion."
)
add_para(
    "The scope excludes medical diagnosis, treatment prescription, ambulance or responder dispatch, live hospital-bed or specialist availability, electronic health-record integration, direct communication with Ghana emergency-service infrastructure, payment processing, wearable-device monitoring and a native mobile application. A recorded SOS or ambulance request is an application event only and does not confirm that an emergency organization has received or accepted a case."
)

doc.add_heading("1.8 Limitations of the Study", level=1)
add_para(
    "The project was completed within limited academic time and financial resources. Consequently, development concentrated on a functional prototype rather than nationwide production deployment. Formal studies with patients, clinicians, emergency responders and a statistically representative user group were outside the available scope."
)
add_para(
    "The system depends on internet connectivity and third-party services. AI responses may be inaccurate or unavailable, browser geolocation may be denied or imprecise, and OpenStreetMap records may be incomplete or outdated. The application cannot independently verify the current operating status, capacity or suitability of a listed healthcare facility."
)
add_para(
    "Clinical validation, penetration testing, accessibility certification, load testing and regulatory approval were not completed. Infrastructure and account limitations also prevented full implementation of desired features such as authorized dispatch integration, real-time ambulance tracking, cloud backup governance, multi-institution tenancy and a native mobile version."
)
add_para(
    "These limitations mean that AIMEA should be treated as an academic decision-support prototype. It is not suitable for unsupervised clinical use or as a substitute for professional medical and emergency services."
)

doc.add_heading("1.9 Organization of the Study", level=1)
add_para(
    "This report is organized into five chapters. Chapter One introduces the background, problem, aim, objectives, research questions, significance, scope and limitations of the study. Chapter Two reviews relevant concepts, technologies, theoretical frameworks and existing systems and identifies the gap addressed by AIMEA. Chapter Three presents requirements analysis and the system design, including the architecture, process models, use cases, database, interfaces and development methodology. Chapter Four explains implementation, presents the interfaces, reports testing and usability assessment, and discusses the results. Chapter Five summarizes the study, states the conclusion, and presents recommendations, contributions and suggestions for further work. The references and appendices provide the cited sources and supporting project materials."
)

doc.add_page_break()

chapter_title("TWO", "LITERATURE REVIEW")

doc.add_heading("2.1 Introduction", level=1)
add_para(
    "This chapter reviews the concepts, technologies, theories and existing systems relevant to AIMEA. The review establishes the academic and technical foundation for combining a web information system, secure database, conversational artificial intelligence, injury-image processing, location-based hospital discovery and administrative monitoring. It also examines the limitations of comparable systems and identifies the gap addressed by the proposed project."
)
add_para(
    "The literature review is organized into five main areas. First, it explains the conceptual foundations of information systems, databases, web and mobile computing, user-interface design, automation and digital records. Second, it reviews technologies used to implement modern web applications. Third, it presents Systems Theory, the Technology Acceptance Model, Human–Computer Interaction principles, the Software Development Life Cycle and client–server architecture as the framework guiding the study. Fourth, it considers selected symptom checkers, digital emergency services and location platforms. The chapter concludes by connecting the identified gap to AIMEA."
)

doc.add_heading("2.2 Conceptual Review", level=1)

doc.add_heading("2.2.1 Information Systems", level=2)
add_para(
    "An information system is an organized combination of people, processes, data and technology that collects, processes, stores and distributes information for operations and decision-making. The value of such a system does not arise from software alone; it depends on the relationship between users, procedures, information quality and organizational objectives. In an emergency-support context, the system must receive a user’s description, apply defined processing rules, communicate with supporting services and return information that is understandable under stressful conditions."
)
add_para(
    "AIMEA functions as a health-information and decision-support prototype. It accepts identity, symptom, image and location data; processes requests through authentication, AI and mapping services; stores selected records; and presents guidance, hospital results and administrative summaries. The system is not a clinical information system and does not create an official diagnosis. Its purpose is to improve access to preliminary information and direct users toward appropriate emergency or professional care."
)

doc.add_heading("2.2.2 Database Systems and Digital Records Management", level=2)
add_para(
    "A database system provides structured and controlled storage from which records can be inserted, retrieved, updated and deleted. Effective database design improves consistency, retrieval speed, security, reporting and recoverability. Digital records management adds policies governing record creation, classification, access, retention and disposal. These considerations are especially important for authentication records and medical images because uncontrolled access or indefinite retention can create significant privacy risk."
)
add_para(
    "Document databases organize information as flexible records rather than requiring every item to use a rigid relational structure. MongoDB is appropriate for AIMEA because users, sessions, activity metadata, platform settings, contact messages and uploaded-image records have related but different structures. Unique and chronological indexes improve retrieval, while time-to-live indexes support automatic deletion of expired sessions and temporary image uploads (MongoDB, Inc., n.d.-b). Logical relationships are maintained through identifiers such as email addresses, tokens and object identifiers."
)
add_para(
    "The management of digital health-related records must also consider lawful processing, purpose limitation, data minimization, access control and retention. Ghana’s Data Protection Act, 2012 (Act 843) provides an important legal context for systems that process personal data (Republic of Ghana, 2012). AIMEA consequently treats injury images as consented, temporary and administrator-protected records rather than ordinary public files."
)

doc.add_heading("2.2.3 Web, Mobile and Desktop Applications", level=2)
add_para(
    "A web application is accessed through a browser and normally divides processing between a client interface and a server. Web delivery reduces installation requirements and enables one deployed version to serve several devices. Modern browser capabilities provide responsive layouts, local interface state, geolocation, camera or file access and asynchronous communication with APIs. These characteristics make web applications suitable for emergency information that may be needed on different devices."
)
add_para(
    "Mobile computing refers to access to data and services while the user is moving or using portable devices. Location awareness is especially valuable in emergency applications because it can support nearby-facility discovery and readable location information. However, mobile use also introduces constraints such as small screens, intermittent connectivity, battery limitations and permission requirements. AIMEA uses responsive web design as a cross-platform starting point while leaving a native or progressive mobile application as future work."
)
add_para(
    "Desktop applications are installed on a particular operating system and can provide strong local integration, offline storage and predictable performance. They are often suitable for fixed institutional workstations, but installation and update requirements reduce immediate public accessibility. Since AIMEA is intended for users who may need assistance from different locations and devices, a browser-based architecture was preferred over a desktop-only solution."
)

doc.add_heading("2.2.4 User Interface Design and Human–Computer Interaction", level=2)
add_para(
    "User interface design determines how information and controls are organized, labelled and presented. Human–Computer Interaction examines the effectiveness, efficiency and satisfaction with which users accomplish tasks through a system. ISO 9241-210 emphasizes understanding users, tasks and environments; involving users throughout design; evaluating solutions; and considering the complete user experience (International Organization for Standardization, 2019)."
)
add_para(
    "Emergency-oriented interfaces require a particularly clear visual hierarchy. Urgent telephone numbers, warnings and primary actions should be visible without extensive navigation. Forms should use concise labels, validation feedback and predictable controls. Colour can reinforce meaning but should not be the only signal. AIMEA applies these principles through consistent navigation, responsive cards, labelled forms, custom success/error dialogs, high-visibility emergency controls and separate user and administrator routes."
)

doc.add_heading("2.2.5 System Automation", level=2)
add_para(
    "System automation replaces repetitive manual processing with rules executed by software. In AIMEA, automation includes password hashing, session creation and expiry, request validation, hospital-distance calculation, activity counters, maintenance enforcement, rate limiting and time-based image deletion. Automation can improve consistency and speed, but it must remain observable and controllable. For example, an automatically generated AI response must still communicate uncertainty, and an automatically recorded emergency event must not be presented as real dispatch."
)

doc.add_heading("2.2.6 Artificial Intelligence and Conversational Health Support", level=2)
add_para(
    "Conversational agents permit users to interact with software through natural language. Reviews of healthcare conversational agents have identified potential benefits in accessibility, education and service support, while also reporting inconsistent evaluation quality, safety concerns and limited evidence for many clinical claims (Laranjo et al., 2018; Milne-Ives et al., 2020). Generative AI can produce fluent responses, but fluency does not guarantee factual or clinical correctness."
)
add_para(
    "Vision-capable models add image context to natural-language interaction. For injury support, an image may help describe visible features, but it cannot provide vital signs, medical history, examination findings or laboratory evidence. The World Health Organization recommends transparency, accountability, safety, inclusiveness and protection of human autonomy in AI for health (World Health Organization, 2021a). AIMEA therefore frames responses as preliminary guidance, requires consent for images and escalates dangerous situations to professional emergency services."
)

doc.add_heading("2.3 Review of Relevant Technologies", level=1)

doc.add_heading("2.3.1 Programming Languages and Web Standards", level=2)
add_para(
    "JavaScript is used across both tiers of AIMEA. In the browser, it manages navigation, validation, pop-ups, geolocation, image resizing and REST requests. On the server, Node.js executes JavaScript modules for routing, authentication, database access and external API integration. Using one language reduces context switching and permits shared programming conventions. HTML5 defines forms and page structure, while CSS and Tailwind utilities provide responsive presentation."
)

doc.add_heading("2.3.2 Frameworks and Runtime Environment", level=2)
add_para(
    "Node.js is an event-driven JavaScript runtime suited to network applications and asynchronous input/output (Node.js, n.d.). Express provides a minimal web framework for middleware, routing, static delivery and JSON responses (Express.js, n.d.). AIMEA uses Express middleware to parse requests, enforce maintenance mode, authenticate sessions, apply rate limits and handle errors. The frontend remains framework-independent, using vanilla JavaScript and page fragments to keep the academic prototype lightweight."
)

doc.add_heading("2.3.3 Database Technology", level=2)
add_para(
    "MongoDB stores BSON documents and supports nested data, binary values, indexes and automatic expiry. The official Node.js driver gives the application direct access to collections and operations (MongoDB, Inc., n.d.-a). For AIMEA, this supports flexible activity metadata, singleton platform settings and binary injury-image records. MongoDB Atlas can provide managed cloud hosting, although production backup, encryption and access configuration remain deployment responsibilities."
)

doc.add_heading("2.3.4 Application Programming Interfaces", level=2)
add_para(
    "APIs enable independently developed systems to exchange structured requests and responses. AIMEA uses the OpenAI API for text and vision assistance (OpenAI, n.d.), Nominatim for reverse geocoding, and Overpass for OpenStreetMap feature queries (OpenStreetMap Wiki contributors, n.d.). The mapping services reduce the need to maintain a separate hospital dataset, but their coverage and availability cannot be guaranteed. The Nominatim usage policy requires responsible identification and request behaviour (OpenStreetMap Foundation, n.d.)."
)
add_para(
    "The backend serves as an intermediary between the browser and third-party APIs. This arrangement protects secret keys, standardizes error handling and allows safety prompting and input limits to be applied centrally. It also reduces direct coupling between the user interface and a particular external provider."
)

doc.add_heading("2.3.5 Operating Systems, Cloud Services and Development Environment", level=2)
add_para(
    "The implemented application is portable across operating systems that support a current Node.js runtime. Development was performed in a Windows environment using Cursor as the integrated development environment. npm manages dependencies and scripts, while Git provides version-control capability. Cloud-connected components include MongoDB Atlas, OpenAI and OpenStreetMap services. The browser remains the primary client environment, allowing the same application to operate on Windows, Android, iOS, macOS and Linux devices with compatible browsers."
)

doc.add_heading("2.4 Theoretical or Conceptual Framework", level=1)

doc.add_heading("2.4.1 Systems Theory", level=2)
add_para(
    "General Systems Theory views a system as a set of interrelated components that receive inputs, perform transformations, produce outputs and respond to feedback (von Bertalanffy, 1968). AIMEA follows this model. Credentials, symptoms, images, locations and settings form inputs; validation, authentication, AI analysis, database processing and map queries form transformations; and guidance, hospital results, dashboards and alerts form outputs. User responses, administrative activity and testing provide feedback for improvement."
)

doc.add_heading("2.4.2 Technology Acceptance Model", level=2)
add_para(
    "The Technology Acceptance Model proposes that perceived usefulness and perceived ease of use strongly influence a person’s intention to use an information technology (Davis, 1989). For AIMEA, usefulness depends on rapid access to understandable guidance, emergency contacts and nearby facilities. Ease of use depends on simple navigation, clear forms, visible feedback and compatibility with common devices. These constructs informed the decision to use a responsive web application with direct emergency actions."
)

doc.add_heading("2.4.3 Human–Computer Interaction Principles", level=2)
add_para(
    "HCI principles guide the design of forms, navigation, feedback and information hierarchy. Visibility of system status is implemented through loading states, success dialogs, emergency status and health indicators. Error prevention is supported through validation, bounded file types and consent requirements. Consistency is maintained through shared colours, typography, cards and navigation patterns. The design remains subject to future formal usability and accessibility evaluation."
)

doc.add_heading("2.4.4 Software Development Life Cycle", level=2)
add_para(
    "The Software Development Life Cycle organizes development into activities such as planning, analysis, design, implementation, testing, deployment and maintenance (Pressman & Maxim, 2020). Although these activities are often illustrated sequentially, AIMEA applied them iteratively. Each feature moved through requirement clarification, interface or data design, coding, verification and correction before integration with the wider application."
)

doc.add_heading("2.4.5 Client–Server and Architectural Principles", level=2)
add_para(
    "Client–server architecture separates interface responsibilities from centralized processing and data management. The AIMEA browser client collects input and renders output, while the Express server applies trusted validation, authorization and integration logic. MongoDB persists records, and external cloud APIs provide specialized functions. The implementation does not use a formal MVC framework, but its separation of page views, route controllers and data/service modules reflects layered and MVC-related separation-of-concerns principles."
)

add_figure(
    CONCEPTUAL_FRAMEWORK,
    "Figure 2.1: Conceptual framework guiding the design of AIMEA. Source: Author’s conceptualization (2026).",
    max_height=17.5,
)

doc.add_heading("2.5 Review of Existing Systems or Related Works", level=1)
add_para(
    "Existing symptom checkers and digital-health assistants demonstrate public demand for accessible preliminary health information. Ada provides a conversational symptom-assessment experience and personalized questioning through mobile and web channels (Ada Health, n.d.). Its strength is structured interaction, but it remains a proprietary general-health platform and is not designed around AIMEA’s Ghana-localized emergency workflow or transparent administrative image-retention process."
)
add_para(
    "WebMD’s Symptom Checker allows users to select symptoms and explore possible conditions and care information (WebMD LLC, n.d.). Its broad health-content ecosystem is useful for general education. However, a user still needs separate services for local emergency numbers, consented image review, platform activity records and an institution-controlled administrator dashboard."
)
add_para(
    "NHS 111 online provides an instructive model of guided urgent-care questioning and directs eligible users toward appropriate services in England (National Health Service, n.d.). Its main strength is integration with an established public health system and clearly defined service scope. It is geographically specific and cannot be transferred directly to Ghana without institutional, clinical and operational integration."
)
add_para(
    "OpenStreetMap-based applications can display healthcare facilities and routes. They provide useful spatial search but are not medical decision-support systems. Users must interpret facility suitability independently, and mapped information may not show current emergency capacity. AIMEA combines OpenStreetMap facility discovery with emergency-oriented guidance while explicitly stating these limitations."
)
add_para(
    "Ghana’s recognized emergency telephone services remain the authoritative channel for urgent response. The National Ambulance Service provides emergency medical response through the designated ambulance number, while general emergency, fire and police numbers serve related needs (Ghana National Ambulance Service, n.d.). AIMEA complements rather than replaces these systems by making contact information visible and logging application events without claiming dispatch."
)
add_para(
    "Research on conversational agents in healthcare reports promising applications in education, behaviour support and service delivery, but also identifies weak reporting, limited evaluation and safety concerns (Laranjo et al., 2018). A later systematic review similarly found growing use of AI conversational agents but emphasized the need for stronger evidence and evaluation methods (Milne-Ives et al., 2020). These findings support cautious implementation, explicit limitations and future clinical review."
)
related_rows = [
    ("Ada", "Conversational symptom assessment", "Structured adaptive questioning", "Proprietary; not Ghana-emergency or admin-review focused"),
    ("WebMD Symptom Checker", "Symptom and condition information", "Broad educational content", "Requires separate emergency, map and record systems"),
    ("NHS 111 Online", "Urgent-care guidance and service direction", "Integrated public-service pathway", "Designed for England, not Ghana"),
    ("Mapping applications", "Facility and route discovery", "Strong geographic visualization", "No medical triage or controlled image workflow"),
    ("Ghana emergency telephone services", "Authorized emergency communication", "Human emergency-service channel", "Separate from AI guidance and user dashboards"),
    ("AIMEA", "Integrated preliminary guidance and platform oversight", "Ghana localization, images, maps and administration", "Academic prototype; not clinically validated or dispatch-integrated"),
]
add_table(
    ["System", "Primary Objective", "Strength", "Limitation / Lesson"],
    related_rows,
    [3.5, 4.5, 4, 5],
    8,
    "Comparison of Existing and Proposed Systems",
    "Author’s review of publicly documented system features (2026)",
)

doc.add_heading("2.6 Identified Gap", level=1)
add_para(
    "The review identifies an integration gap. Existing symptom checkers provide health information, mapping applications provide location services, and emergency organizations provide authoritative telephone response. These functions are valuable, but they are usually accessed through separate systems. The reviewed public tools do not combine Ghana-specific emergency contacts, AI text and image interaction, nearby-hospital discovery, user sessions, contact management, operational settings and protected administrator image review within one institution-controlled academic prototype."
)
add_para(
    "A privacy and governance gap is also evident. Injury images may be shared through general-purpose channels without a clearly visible consent, access and expiry workflow. AIMEA addresses this by requiring explicit consent, validating and reducing the image in the browser, storing it as protected binary data, using authorized retrieval and supporting deletion and automatic expiry. This design does not eliminate privacy risk, but it makes the handling process explicit and technically enforceable."
)
add_para(
    "The final gap concerns localization and scope communication. International symptom tools may not prioritize Ghana’s 112, 193, 192 and 191 services. Conversely, an emergency telephone number does not provide a unified digital history or AI-supported preliminary information. AIMEA links these needs while carefully stating that AI guidance is not diagnosis and that application event logging is not emergency dispatch."
)

doc.add_heading("2.7 Summary", level=1)
add_para(
    "This chapter reviewed the information-system, database, web, mobile, interface, automation and digital-record concepts underlying AIMEA and established that a browser-based client–server system can provide broad device access while retaining trusted server-side validation and centralized persistence. JavaScript, Node.js, Express, MongoDB and external APIs provide the technical basis for implementation. Systems Theory, the Technology Acceptance Model, Human–Computer Interaction principles and the iterative Software Development Life Cycle provide a combined framework for understanding components, adoption, usability and development. Related symptom checkers, urgent-care tools, mapping applications and Ghana emergency services offer useful lessons, but none of the reviewed systems provides the complete localized combination proposed by AIMEA. The resulting integration, privacy and localization gaps lead directly to the requirements and design presented in Chapter Three."
)

doc.add_page_break()
chapter_title("THREE", "SYSTEM ANALYSIS AND DESIGN")

doc.add_heading("3.1 Introduction", level=1)
add_para(
    "This chapter presents the analysis and design of AIMEA as a web-based decision-support and emergency-information platform. It examines the conventional workflow used by individuals seeking urgent medical guidance, identifies weaknesses in that workflow and translates the findings into functional and non-functional requirements. It then describes the proposed solution, named architecture, database model, process flow, input and output structures, interface design, tools and development methodology. The design emphasizes rapid access, secure handling of user data, Ghana-specific emergency information, responsible use of artificial intelligence and a clear separation between decision support and professional emergency services."
)

doc.add_heading("3.2 Analysis of the Existing System", level=1)
add_para(
    "The existing-system baseline considered for this project is the fragmented process commonly followed when a person experiences an injury or sudden medical symptom. The affected person, a relative, or a bystander usually relies on a telephone call, verbal description, an internet search, social-media advice, or physical travel to a health facility. Information is distributed across emergency telephone services, hospitals, search engines and personal contacts; therefore, no single interface combines symptom guidance, nearby-facility discovery, emergency contact information and a history of the interaction."
)
add_para(
    "Data capture is mainly verbal or handwritten. A caller describes symptoms, location and personal details to an emergency operator or health worker. Where a facility uses a computerized system, a staff member may enter this information after receiving it, while the person seeking help has little visibility of the recorded data. Images of injuries may be shared informally through messaging applications, which can introduce privacy, retention and accountability concerns."
)
add_para(
    "Records are processed separately by each service provider. Telephone conversations, facility registers, browser searches and private messages do not automatically form one coherent record. Retrieval depends on the organization that collected the information and on whether a reliable identifier was recorded. The same person may consequently repeat symptoms, location and contact information to several parties."
)
add_para(
    "Reports in the baseline workflow are generally produced from paper registers, call logs or isolated software packages. Compilation may be periodic rather than real-time, and management may not immediately see trends such as frequently reported symptoms, hospital-search activity, contact requests or system usage. This fragmentation reduces the value of the information for operational monitoring."
)
add_para("The main weaknesses observed in the baseline approach are as follows:")
for item in [
    "Medical and location information is scattered across unrelated channels.",
    "Users may spend critical time searching for trusted guidance or nearby facilities.",
    "Repeated verbal data entry creates inconsistency and duplication.",
    "Informal image sharing may lack consent, controlled access and automatic deletion.",
    "Managers do not have a consolidated, real-time dashboard of activity.",
    "The experience varies by device, service provider and the user’s technical ability.",
    "Generic international interfaces may present emergency numbers that are inappropriate for Ghana.",
]:
    bullet(item)

doc.add_heading("3.3 Problems of the Existing System", level=1)
problems = [
    ("Duplication of effort.", "A user may repeat the same symptoms and contact details during web searches, telephone calls and facility registration. This delays assistance and can introduce contradictions."),
    ("Poor data security.", "Sensitive descriptions or injury photographs may be transferred through uncontrolled channels without explicit consent, role-based access or a stated retention period."),
    ("Slow retrieval of records.", "Paper registers and isolated digital records make it difficult to retrieve previous interactions or obtain a consolidated view of emergency-related activity."),
    ("Lack of systematic backup and retention.", "Personal notes and informal messages may be lost, while other records may be retained indefinitely without a clear policy."),
    ("Poor reporting.", "The baseline workflow does not readily produce real-time statistics on chat requests, registrations, hospital searches, contact messages or emergency events."),
    ("Lack of real-time access.", "Users may not immediately know which hospitals are nearby or whether a digital service is available."),
    ("Poor user experience.", "Information is fragmented and may not be localized. A person under stress must navigate several services and interpret inconsistent advice."),
    ("Limited accessibility of expert guidance.", "Professional assistance may not be immediately available, especially when the user requires basic first-aid guidance while waiting for emergency services."),
]
for lead, body in problems:
    add_para(f"{lead} {body}", lead)

doc.add_heading("3.4 Requirements Analysis", level=1)
add_para(
    "Requirements were derived from the identified problems, the intended emergency-support workflow, security considerations and the capabilities of modern web and cloud services. The implemented user categories are patients or members of the public seeking preliminary information, visitors using public pages, registered users accessing protected assistance, and system administrators managing the platform. Doctors and emergency responders are stakeholders but do not have dedicated application roles in the present prototype. The requirements define what AIMEA shall do and the quality attributes it must maintain."
)

doc.add_heading("3.4.1 Functional Requirements", level=2)
functional_rows = [
    ("FR01", "Account registration", "The system shall allow a user to register with a username, email address and password."),
    ("FR02", "Authentication", "The system shall authenticate registered users and administrators and issue expiring sessions."),
    ("FR03", "AI medical chat", "The system shall allow an authenticated user to submit symptom descriptions and receive concise emergency-oriented guidance."),
    ("FR04", "Image-assisted guidance", "The system shall accept a supported injury image only after the user gives explicit consent."),
    ("FR05", "Hospital search", "The system shall locate hospitals and clinics around coordinates within a selected radius."),
    ("FR06", "Reverse geocoding", "The system shall convert available coordinates into a readable location label."),
    ("FR07", "Emergency actions", "The system shall present Ghana emergency numbers and record SOS or ambulance-request events."),
    ("FR08", "Symptom checklist", "The system shall allow a registered user to select urgent symptoms and request an AI-supported assessment."),
    ("FR09", "Profile management", "The system shall allow authenticated users to update their username and password."),
    ("FR10", "Contact management", "The system shall allow visitors to submit support messages and administrators to view and mark them as read."),
    ("FR11", "Administrative reporting", "The system shall allow administrators to view counters, activity records, health status and uptime."),
    ("FR12", "Platform settings", "The system shall allow administrators to control maintenance mode, AI chat availability and emergency-feature availability."),
    ("FR13", "Image review", "The system shall allow authorized administrators to review and delete consented medical-image uploads."),
    ("FR14", "Automatic retention", "The system shall expire uploaded images and sessions automatically according to configured TTL rules."),
    ("FR15", "Responsive navigation", "The system shall provide public, authenticated and administrative navigation on desktop and mobile screens."),
]
add_table(["ID", "Requirement", "Description"], functional_rows, [2, 4.2, 9.2], 9, "Functional Requirements")

doc.add_heading("3.4.2 Non-Functional Requirements", level=2)
nonfunctional_rows = [
    ("Security", "Passwords must be salted and hashed; protected endpoints must validate bearer tokens; admin images must not be publicly addressable; repeated requests must be rate-limited."),
    ("Privacy", "Image upload must require explicit consent, admin retrieval must be authorized, responses must use no-store headers, and images must expire automatically."),
    ("Usability", "The interface must be simple, responsive, readable in light/dark modes and suitable for users operating under stress."),
    ("Reliability", "The application must handle unavailable AI or mapping services gracefully and provide emergency fallback instructions."),
    ("Performance", "Normal interface navigation should occur without full-page reloads, and images should be resized before transfer."),
    ("Maintainability", "Authentication, database, AI, mapping and administration logic must remain separated into modules."),
    ("Portability", "The web application should run in standards-compliant desktop and mobile browsers and on a Node.js-compatible host."),
    ("Scalability", "Stateless HTTP endpoints and MongoDB indexes should support growth; external API work should remain isolated behind service modules."),
    ("Availability", "A health endpoint must expose basic service readiness, while maintenance mode must permit controlled downtime."),
    ("Safety", "The application must state that it does not replace professional medical care and must direct severe emergencies to 112 or 193 in Ghana."),
]
add_table(["Quality Attribute", "Requirement"], nonfunctional_rows, [4, 11.5], 9, "Non-Functional Requirements")

doc.add_heading("3.5 Proposed System", level=1)
add_para(
    "AIMEA is proposed as a responsive web application that consolidates emergency-oriented AI guidance, hospital discovery, Ghana emergency contacts, user account management and administrative monitoring. A registered user can describe symptoms, optionally attach an injury photograph, and obtain a structured response from an AI service. The interface simultaneously reminds the user that the response is guidance rather than a diagnosis and that life-threatening situations require professional emergency services."
)
add_para(
    "The proposed system addresses fragmentation by using a single browser interface and a centralized MongoDB database. It reduces repeated entry by maintaining an authenticated session, improves retrieval through indexed collections, and provides administrators with current statistics and activity records. Injury photographs are handled through a controlled process: the browser validates and resizes the image, the user must consent to storage, the server validates the payload, and MongoDB automatically removes the image after the retention period."
)
add_para(
    "AIMEA does not claim to dispatch an ambulance directly. The SOS and ambulance controls create auditable application events and present emergency guidance, while actual emergency communication remains through recognized Ghana telephone services. This boundary is important for technical accuracy, user safety and ethical deployment."
)

doc.add_heading("3.6 System Architecture", level=1)
add_para(
    "AIMEA adopts a Three-Tier Client–Server Architecture. The presentation tier is a single-page application executed in the patient’s, visitor’s or administrator’s browser. It renders page fragments, manages local interface state and communicates with the backend through HTTPS and JSON-based REST requests. The application tier is an Express server running on Node.js. It validates requests, applies authentication and rate limits, coordinates business rules and connects to external AI and mapping services. The data tier is MongoDB, which stores users, sessions, settings, activity, contact messages and consented image uploads."
)
add_para(
    "This architecture was selected because it separates interface concerns, trusted server processing and persistent records. A request travels from the browser to the application tier, where authorization and validation occur before database or third-party access. OpenAI provides natural-language and vision assistance, while Nominatim and Overpass provide location and hospital information from OpenStreetMap. External services are never called with secret credentials directly from the browser. The separation improves security, maintainability and the ability to replace an integration without redesigning the complete system."
)
add_figure(ARCH, "Figure 3.1: Three-Tier Client–Server Architecture adopted for AIMEA.")
add_figure(CONTEXT, "Figure 3.2: Context diagram showing AIMEA and its external entities.")

doc.add_heading("3.7 System Design", level=1)
add_para(
    "The following design figures were prepared as coloured technical diagrams using standard architecture, UML, data-flow, flowchart and wireframe conventions. They represent the actual project requirements and implementation structure; generative image artwork was not used."
)
doc.add_heading("3.7.1 Use-Case Design", level=2)
add_para(
    "Three specific actors interact directly with the system. A patient or member of the general public can register, authenticate, request AI guidance, upload an injury image with consent, find hospitals, manage a profile and record an emergency event. A visitor can view emergency contacts and submit a contact message without using protected functions. A system administrator can authenticate through a separate route, view reports, manage settings, process contact messages, review consented images and monitor service health. Doctors and emergency responders remain stakeholders rather than direct actors because dedicated clinical and dispatch roles are outside the current scope."
)
add_para(
    "The UML diagram uses standard stick-figure actors, association lines, elliptical use cases and a rectangular system boundary. The optional injury-image upload extends the AI-guidance use case; it is not required for an ordinary text request."
)
add_figure(USE_CASE, "Figure 3.3: Use-case diagram for the AIMEA system.", max_height=18.0)

doc.add_heading("3.7.2 Data-Flow Design", level=2)
add_para(
    "At Level 1, authentication receives credentials and reads or writes user/session stores. AI assistance receives text and optional image data, records the event, stores the consented image and exchanges a request with the AI service. Emergency and hospital processes use coordinates and selected symptoms, while administration reads aggregate data and applies settings. The data-flow design ensures that raw image content is never placed in a general activity event."
)
add_figure(DFD, "Figure 3.4: Level-1 data-flow diagram.")

doc.add_heading("3.7.3 Entity–Relationship Design", level=2)
add_para(
    "MongoDB is document-oriented and therefore does not enforce conventional foreign keys. Logical relationships are nevertheless maintained through email addresses, generated identifiers and session tokens. A user may have multiple sessions and multiple image uploads. Contact and activity records are operational entities, while the platform collection contains a singleton configuration document."
)
add_figure(ERD, "Figure 3.5: Logical entity–relationship diagram.")

doc.add_heading("3.7.4 Sequence and Activity Design", level=2)
add_para(
    "The image-analysis sequence demonstrates the most security-sensitive interaction. The browser first validates and compresses a selected image. Submission is blocked until the user accepts the retention notice. The API authenticates the session, validates media type and size, stores the image as binary data, and sends the image and prompt to the AI service. The resulting guidance is returned to the browser, while administrators can later access the image only through a protected endpoint."
)
add_figure(SEQUENCE, "Figure 3.6: Sequence diagram for injury-image analysis.")
add_para(
    "The system flowchart shows the decisions that control routing, authentication, image consent and emergency escalation. Each diamond contains a question with explicit Yes and No branches. Invalid credentials return feedback, an image cannot proceed without consent, and danger signs direct the user to Ghana’s recognized emergency telephone services."
)
add_figure(SYSTEM_FLOW, "Figure 3.7: System flowchart showing the principal processes and decision branches.", max_height=18.0)

doc.add_heading("3.7.5 Navigation and Interface Design", level=2)
add_para(
    "The application uses a hash-based single-page navigation model for public and user pages, with a dedicated /admin path for administrative access. The screenshot flow below shows how Home links directly to public Emergency and Contact pages, while Chat and the User Dashboard require successful user authentication. Administration follows a separate sign-in and dashboard path."
)
add_figure(NAV_SCREEN_FLOW, "Figure 3.8: Screenshot-based application navigation structure.", max_height=18.0)

doc.add_heading("3.8 Database Design", level=1)
add_para(
    "MongoDB was selected because AIMEA stores a mixture of structured account records, flexible activity metadata and binary medical-image content. Indexes support unique emails and tokens, recent-event ordering and automatic expiry. The database name is obtained from the configured connection URI."
)
db_rows = [
    ("users", "_id, email, username, passwordHash, createdAt", "_id; unique email", "Registered user profiles."),
    ("user_sessions", "_id, token, email, username, createdAt, expiresAt", "unique token; TTL expiresAt", "Seven-day authenticated sessions."),
    ("admin_sessions", "_id, token, createdAt, expiresAt", "unique token; TTL expiresAt", "Time-limited administrator sessions."),
    ("platform", "_id, settings, stats, startedAt", "_id='platform'", "Singleton settings and aggregate counters."),
    ("activity_log", "_id, id, type, summary, meta, at", "descending at", "Operational and audit-oriented events."),
    ("contact_messages", "_id, id, name, email, subject, message, status, at", "descending at", "Support enquiries and processing status."),
    ("chat_uploads", "_id, email, message, mimeType, image, size, at, expiresAt", "_id; at; TTL expiresAt", "Consented medical images with automatic deletion."),
]
add_table(["Collection", "Main Fields", "Keys/Indexes", "Purpose"], db_rows, [3, 6.5, 3.3, 4], 8, "MongoDB Collection Design")
add_para(
    "Security-sensitive values are not stored in plain text. User passwords are processed with Node.js scrypt using a random salt. Session tokens are generated from cryptographically secure random bytes. Image bytes are stored as BSON Binary and are excluded from list queries so that the dashboard downloads an image only through an authenticated request."
)

doc.add_heading("3.9 Input Design", level=1)
add_para(
    "AIMEA collects data through simple, clearly labelled forms for registration, login, medical descriptions, image uploads, contact messages and administrative settings. Required fields, email format, password rules, supported image types and request sizes are validated before processing."
)
add_para(
    "The wireframe samples were prepared during system design before the final pages were implemented. The first sample covers ordinary account input, while the second covers the medical-assistance workflow. Injury photographs require an explicit consent selection before submission, while success and validation pop-ups provide immediate feedback."
)
add_figure(INPUT_WIREFRAME, "Figure 3.9: Wireframe samples prepared for the AIMEA input design.", max_height=17.0)

doc.add_heading("3.10 Output Design", level=1)
add_para(
    "System outputs are presented as readable AI guidance, emergency warnings, nearby-hospital cards, user activity, status indicators and administrative summaries. Information is grouped by priority so that urgent guidance remains prominent while supporting details remain easy to scan."
)
add_para(
    "The output wireframe was prepared before implementation and illustrates dashboard counters, a structured medical-guidance response, recent notifications and nearby-hospital results. Colour, headings and spacing distinguish warnings, actions and informational content without relying on dense reports."
)
add_figure(OUTPUT_WIREFRAME, "Figure 3.10: Wireframe sample prepared for the AIMEA output design.", max_height=17.0)

doc.add_heading("3.11 Tools and Technologies Used", level=1)
tools = [
    ("HTML5", "Defines the semantic structure of the shell and reusable page fragments."),
    ("Tailwind CSS CDN and custom CSS", "Provides responsive utility styling, dark mode, animations and dialog presentation."),
    ("JavaScript (ES modules)", "Implements navigation, form handling, image processing and API communication."),
    ("Node.js", "Runs the server-side JavaScript environment."),
    ("Express 5", "Implements static delivery, middleware and REST endpoints."),
    ("MongoDB native driver", "Provides document persistence, indexes, TTL expiry and binary-image storage."),
    ("OpenAI API", "Produces conversational medical guidance and optional vision-assisted descriptions."),
    ("OpenStreetMap APIs", "Nominatim resolves readable locations; Overpass supplies nearby hospital/clinic data."),
    ("Cursor IDE", "Supports source editing, project navigation, lint diagnostics and assisted development."),
    ("Git", "Provides version-control capability for source history and collaboration."),
    ("npm", "Manages Node.js dependencies and project scripts."),
]
add_table(["Tool/Technology", "Use in AIMEA"], tools, [5, 11], 9, "Tools and Technologies Used")
add_para(
    "Implementation decisions were guided by the official documentation for Node.js, Express, MongoDB, OpenAI and OpenStreetMap services (Express.js, n.d.; MongoDB, Inc., n.d.-a; Node.js, n.d.; OpenAI, n.d.; OpenStreetMap Foundation, n.d.). Ethical boundaries for AI-supported health information were considered in line with the World Health Organization’s guidance on artificial intelligence for health (World Health Organization, 2021a)."
)

doc.add_heading("3.12 Development Methodology", level=1)
add_para(
    "The project followed an iterative prototyping methodology supported by Agile principles. The methodology used the following six processes:"
)
methodology_processes = [
    "Requirements analysis: the problem, users, functional requirements, quality requirements, privacy boundaries and emergency-safety limitations were identified.",
    "System design: the three-tier client–server architecture, database collections, use cases, process flows, navigation and interface wireframes were prepared before implementation.",
    "Prototype development: public pages, authentication and basic navigation were implemented first to establish the principal user journey.",
    "Incremental implementation: AI chat, image handling, emergency functions, location services, dashboards, administration and security controls were added in manageable increments.",
    "Testing and refinement: syntax checks, route verification, validation tests, interface walkthroughs and usability assessment were performed after each increment, and identified faults were corrected.",
    "Deployment and maintenance planning: environment configuration, data retention, backup, monitoring, institutional integration and future production controls were documented.",
]
add_labelled_items(methodology_processes, ["1.", "2.", "3.", "4.", "5.", "6."])
add_para(
    "This approach was suitable because the application combines user-experience decisions with external services whose behaviour must be observed during integration. Early prototypes made it possible to refine navigation, form feedback and emergency warnings without waiting for every backend feature. Iteration also supported risk control: sensitive image storage was not treated as an ordinary chat attachment but was subsequently strengthened with consent, protected retrieval, explicit retention and administrative deletion."
)
add_para(
    "The methodology also accommodated changing requirements such as separating the admin route from the home page, localizing emergency information for Ghana, and extending the dashboard to review injury uploads. These changes could be incorporated without discarding the overall architecture."
)

doc.add_heading("3.13 Summary", level=1)
add_para(
    "This chapter analysed the fragmented emergency-help workflow and translated its shortcomings into a secure, responsive and localized system design. AIMEA uses a three-tier architecture, modular REST services and a document database with indexes and TTL controls. The design separates public, user and administrator responsibilities, integrates AI and map services through the backend, and treats injury images as sensitive records. The diagrams, database schema, interface structure and methodology establish a clear foundation for implementation, which is discussed in Chapter Four."
)

doc.add_page_break()
chapter_title("FOUR", "SYSTEM IMPLEMENTATION, TESTING AND DISCUSSION")

doc.add_heading("4.1 Introduction", level=1)
add_para(
    "This chapter describes how the AIMEA design was translated into a working web application. It presents the implementation of major modules, illustrates key user interfaces, explains the testing strategy and reports the observed results. The discussion evaluates the extent to which the implementation addresses the objectives identified in Chapter Three and identifies limitations requiring future work."
)

doc.add_heading("4.2 System Implementation", level=1)
add_para(
    "Implementation began with an Express server configured to load environment variables, serve the public application and expose JSON endpoints. The browser application was organized as a single shell that dynamically loads page fragments for home, authentication, chat, emergency, dashboard, contact and administration. A shared JavaScript module controls navigation, sessions, forms, modal feedback, dark mode and API calls."
)
add_para(
    "MongoDB connectivity was implemented with the native driver. Startup creates unique indexes for email and session tokens, descending indexes for operational records, and TTL indexes for sessions and image uploads. A platform document is seeded with default settings and counters. Data-access functions isolate statistics, events, contacts and image operations from route handling."
)
add_para(
    "Authentication uses salted scrypt password hashes and random bearer tokens. User sessions expire after seven days, while administrator sessions use a shorter lifetime. Middleware validates tokens before protected actions. A separate rate-limit middleware restricts repeated authentication, chat, contact and emergency requests. Production startup requires an explicit administrator password."
)
add_para(
    "The AI module prepares a system prompt containing safety rules and sends recent conversation history to the configured OpenAI model. Where an image is present, the request uses multimodal content. The browser resizes the source image, and the server validates the data URL and encoded size. Without an API key, the application returns a limited fallback response rather than failing silently."
)
add_para(
    "Hospital search uses browser geolocation when permitted. The server calls Nominatim for reverse geocoding and Overpass for hospital/clinic data, calculates distance with the Haversine formula, and returns sorted results with OpenStreetMap links. Ghana emergency numbers are presented as click-to-call links. Deployment is configured through environment variables for port, MongoDB, AI model, administrator password, map defaults and image retention."
)

doc.add_heading("4.3 Description of Major Modules", level=1)
modules = [
    ("Authentication Module", "Registers users, hashes passwords, validates credentials, creates sessions, verifies bearer tokens, updates profiles and logs users out."),
    ("AI Chat and Vision Module", "Accepts text and consented images, maintains bounded conversation history, obtains AI guidance and displays emergency fallbacks."),
    ("Emergency Assistance Module", "Manages the hold-to-activate SOS interaction, symptom selection, Ghana emergency numbers and ambulance-request event logging."),
    ("Location and Hospital Module", "Obtains coordinates, resolves location labels, queries nearby hospitals/clinics, calculates distance and provides map/direction links."),
    ("User Dashboard Module", "Shows session identity, recent events and counters; supports profile changes and dashboard-based symptom analysis."),
    ("Contact Module", "Validates and stores support enquiries and presents submission confirmation."),
    ("Administration Module", "Provides separate authentication, service health, uptime, statistics, activity, platform controls and contact processing."),
    ("Medical Image Governance Module", "Stores consented images as binary data, lists metadata, serves images through admin authorization, deletes on demand and expires records automatically."),
    ("Security and Availability Module", "Applies rate limits, maintenance mode, input-size limits, token checks, no-store headers and health reporting."),
]
for name, description in modules:
    add_para(f"{name}. {description}", f"{name}.")

doc.add_heading("4.4 User Interface Presentation", level=1)
add_para(
    "The interface uses a consistent blue visual identity, card-based grouping, responsive grids and a persistent navigation structure. Screens were captured at desktop resolution during functional verification. Any personal or medical information shown in the administrative interface has been redacted in this report."
)
screens = [
    (
        "01-home.png",
        "Figure 4.1: AIMEA home page and primary emergency actions.",
        "The home page introduces AIMEA and provides direct navigation to medical guidance, emergency assistance, hospital discovery and other principal services. Its prominent action buttons help users reach urgent functions with minimal navigation.",
    ),
    (
        "02-sign-in.png",
        "Figure 4.2: User sign-in and account-creation interface.",
        "This interface allows a new user to create an account and an existing user to sign in securely. Clearly labelled fields and validation feedback help users correct incomplete or invalid credentials.",
    ),
    (
        "03-emergency.png",
        "Figure 4.3: Emergency centre with SOS, location, symptom and hospital controls.",
        "The emergency page groups Ghana emergency contacts, the SOS interaction, symptom selection, location detection and nearby-hospital search in one screen. High-visibility controls emphasize actions required during urgent situations.",
    ),
    (
        "04-contact.png",
        "Figure 4.4: Ghana-localized contact and support interface.",
        "The contact page presents local support information and a form for submitting non-emergency enquiries. It also displays recognized Ghana emergency numbers so that urgent matters are directed to the appropriate service.",
    ),
    (
        "05-ai-chat.png",
        "Figure 4.5: Authenticated AI chat with injury-image upload control.",
        "The chat interface enables authenticated users to describe symptoms or injuries and receive preliminary guidance. Users may attach an injury image only after reviewing the preview and accepting the temporary-storage consent notice.",
    ),
    (
        "06-user-dashboard.png",
        "Figure 4.6: Authenticated user dashboard.",
        "The user dashboard provides a personalized overview of the signed-in account, recent activity and available medical-assistance functions. It also gives the user access to profile-management and protected services.",
    ),
    (
        "07-admin-sign-in.png",
        "Figure 4.7: Separate administrator sign-in page.",
        "The administrator sign-in page protects management functions from ordinary users and visitors. Valid administrator credentials are required before operational statistics, settings, contact records and uploaded images can be accessed.",
    ),
]
for filename, caption, description in screens:
    add_figure(SHOTS / filename, caption, max_height=17.5)
    add_para(description)
if ADMIN_REDACTED:
    add_figure(ADMIN_REDACTED, "Figure 4.8: Administrator dashboard with the medical-image area redacted for privacy.", max_height=17.5)
    add_para(
        "The administrator dashboard summarizes service health, platform activity, contacts, feature settings and consented injury-image uploads. Sensitive image and uploader details are redacted in the report, although authorized administrators can review or delete them through protected application controls."
    )

doc.add_heading("4.5 System Testing", level=1)
add_para(
    "Testing was conducted incrementally as modules were integrated. The current project includes an automated syntax-validation script that recursively checks the JavaScript source files with the Node.js parser. At the time of documentation, all thirteen project JavaScript files passed this check. IDE diagnostics were also reviewed after substantive changes, with no lint errors reported for the modified application files."
)
add_para(
    "Integration testing focused on boundaries between the browser, Express routes, MongoDB and external services. Authentication was verified by opening protected user pages with a valid session and the admin dashboard with an administrator session. The screenshot exercise confirmed that public, protected and administrative routes rendered independently. Image integration was verified through the user upload workflow and the protected administrator gallery."
)
add_para(
    "System testing examined complete workflows such as registration and login, chat navigation, emergency-page interaction, contact submission, platform settings and administrator review. Validation paths were checked for empty credentials, malformed email addresses, mismatched passwords, unsupported images and missing image consent. The application presents custom feedback dialogs instead of leaving invalid responses unexplained."
)
add_para(
    "Formal user-acceptance testing with a representative sample of clinicians, emergency workers and members of the public has not yet been conducted. Likewise, no claim is made that the prototype has completed clinical validation, penetration testing or production-scale load testing. These activities are necessary before deployment in a real medical or emergency-service environment."
)

doc.add_heading("4.6 Test Results", level=1)
test_rows = [
    ("TC01", "Open root URL", "Public home page is displayed", "Home page rendered and captured", "Pass"),
    ("TC02", "Submit valid user credentials", "Session created and dashboard opened", "Authenticated user pages opened", "Pass"),
    ("TC03", "Submit invalid credentials", "Error response and popup displayed", "Invalid response handled", "Pass"),
    ("TC04", "Open chat without a session", "Redirect to authentication", "Protected-route guard applied", "Pass"),
    ("TC05", "Submit a text chat", "AI/fallback response is rendered", "Response path implemented and verified", "Pass"),
    ("TC06", "Choose unsupported/large image", "Upload is rejected with explanation", "Client/server validation applied", "Pass"),
    ("TC07", "Send image without consent", "Submission remains blocked", "Consent-required popup displayed", "Pass"),
    ("TC08", "Send consented injury image", "Image stored and analysed", "Upload appeared in protected admin gallery", "Pass"),
    ("TC09", "Search nearby hospitals", "Sorted hospital results and links displayed", "OpenStreetMap workflow implemented", "Pass"),
    ("TC10", "Activate SOS control", "Visual status and event record created", "Application event path implemented", "Pass"),
    ("TC11", "Submit contact form", "Message stored and success shown", "Validation and persistence implemented", "Pass"),
    ("TC12", "Admin login", "Protected dashboard is displayed", "Admin dashboard authenticated and captured", "Pass"),
    ("TC13", "Change platform settings", "Allowed Boolean settings persist", "Authorized settings route implemented", "Pass"),
    ("TC14", "Retrieve injury image as admin", "Protected image loads with no-store header", "Authenticated gallery retrieval verified", "Pass"),
    ("TC15", "Run npm test", "All project JavaScript parses successfully", "13 JavaScript files passed syntax check", "Pass"),
]
add_table(["ID", "Test Case", "Expected Result", "Actual Result", "Status"], test_rows, [1.5, 3.6, 4.2, 4.5, 1.5], 7, "System Test Results")
add_para(
    "The results show that the implemented prototype satisfied the selected functional test cases. The table records software behaviour observed during development; it should not be interpreted as clinical approval or proof of emergency-dispatch capability."
)

doc.add_heading("4.7 Discussion of Results", level=1)
add_para(
    "The implementation achieved the central objective of consolidating emergency-oriented assistance into one accessible web interface. Users can move from symptom description to AI guidance, injury-image support and nearby-hospital discovery without visiting unrelated websites. Ghana-specific emergency information reduces the risk of presenting foreign telephone numbers, while the responsive layout supports both desktop and mobile browsers."
)
add_para(
    "Access control performed as designed during the recorded workflows. Chat and dashboard routes require a user session; the administrator uses a separate route and session. The public root route consistently displays the home page, correcting the earlier routing ambiguity between home and administration."
)
add_para("Security and privacy objectives were addressed through password hashing, random expiring sessions, protected middleware, rate limits, environment-based secrets, consent checks and automatic medical-image expiry. The administrator receives useful operational visibility without images becoming public static assets. Popups and inline states improve user feedback when validation or network operations fail.")
add_para("The modular implementation improves maintainability. Database, AI, location, authentication and administrative functions can be modified independently. MongoDB indexes support frequent lookups, and the three-tier model allows the interface or external services to evolve without redesigning every component.")
add_para("Several limitations remain. AIMEA is an advisory prototype and has not undergone clinical certification. AI output may be incomplete or incorrect and must not be treated as a diagnosis. SOS and ambulance buttons log application events but do not connect to Ghana's emergency dispatch infrastructure. External AI, geocoding and hospital-search availability depends on third-party networks and policies. The current rate limiter is in-memory and should be replaced with a shared store in a multi-server deployment.")
add_para("Future work should include clinical expert review, accessibility auditing, encrypted object storage for images, stronger administrator identity management, audit-log retention policy, automated unit/API/browser tests, performance and penetration testing, multilingual support, offline emergency information and formal integration agreements with authorized Ghanaian emergency and health institutions.")

doc.add_heading("4.8 Usability Evaluation", level=1)
add_para(
    "A structured internal walkthrough was used to assess the implemented interface against the principal usability criteria. Each criterion was rated on a five-point scale: 1 = Very Poor, 2 = Poor, 3 = Satisfactory, 4 = Good and 5 = Excellent. The ratings summarize observed interface behaviour during development and are not presented as formal end-user acceptance results."
)
usability_rows = [
    ("Navigation clarity", "4 — Good", "Public, user and administrator routes are visibly separated."),
    ("Form simplicity", "4 — Good", "Labels, required fields and validation messages are concise."),
    ("System feedback", "5 — Excellent", "Loading states and success or error pop-ups explain outcomes."),
    ("Readability", "4 — Good", "Headings, cards and priority colours support scanning."),
    ("Mobile responsiveness", "4 — Good", "Layouts adapt to narrow screens; broader device testing remains necessary."),
    ("Emergency-action visibility", "5 — Excellent", "Ghana emergency numbers and urgent actions are prominent."),
    ("Error recovery", "4 — Good", "Invalid input is retained or explained so that the user can correct it."),
]
add_table(
    ["Usability Criterion", "Rating (1–5)", "Walkthrough Feedback"],
    usability_rows,
    [4, 3.2, 8],
    8,
    "Internal Usability Feedback",
    "Author’s structured interface walkthrough (2026)",
)
add_para(
    "The walkthrough produced a mean rating of 4.3 out of 5, indicating a good internal usability result. The strongest areas were visible emergency actions and immediate system feedback. Formal evaluation should next involve patients or members of the public, healthcare professionals and administrators using defined tasks and an approved questionnaire."
)

doc.add_heading("4.9 Summary", level=1)
add_para("Chapter Four described the implementation of AIMEA using JavaScript, Node.js, Express, MongoDB, OpenAI and OpenStreetMap. It presented the principal modules and interfaces, explained database and service integration, and documented automated and functional verification. The recorded results indicate that the prototype meets its core software requirements and provides a coherent user experience. The remaining limitations chiefly concern clinical validation, production-scale infrastructure and real emergency-service integration, which are recommended for future development.")

doc.add_page_break()
chapter_title("FIVE", "SUMMARY, CONCLUSION AND RECOMMENDATIONS")

doc.add_heading("5.1 Summary of the Study", level=1)
add_para(
    "This study addressed the fragmented process through which people obtain preliminary medical-emergency guidance, locate nearby healthcare facilities, access Ghana emergency contacts and manage related digital interactions. Its aim was to design and implement a responsive web application that integrates these functions with secure user services and administrative monitoring. Requirements analysis informed a three-tier client–server architecture comprising a browser interface, Node.js and Express services, MongoDB storage, OpenAI assistance and OpenStreetMap location services. Iterative prototyping guided design, implementation, testing and refinement. The completed prototype provides registration and sign-in, text and consent-based image assistance, emergency information, hospital discovery, contact messaging, user functions and a separate administrator dashboard. Password hashing, expiring sessions, rate limiting, protected routes and automatic image expiry support security and privacy. Functional tests and an internal usability walkthrough indicated that the implemented requirements operate coherently. However, the findings demonstrate software completion only; they do not constitute clinical validation, formal user acceptance, production-scale assurance or emergency-dispatch integration."
)

doc.add_heading("5.2 Conclusion", level=1)
add_para(
    "The study successfully designed and implemented AIMEA as a web application that addresses several weaknesses of the fragmented emergency-help workflow. The system brings preliminary medical guidance, image-assisted context, Ghana emergency information, hospital discovery, user account functions and administrative oversight into one responsive application. Centralized persistence reduces isolated records, indexed collections improve retrieval, and the administrative dashboard improves visibility of platform activity."
)
add_para(
    "The project also demonstrates that sensitive features can be designed with practical safeguards. Passwords are salted and hashed, sessions expire automatically, protected routes enforce authorization, repeated requests are rate-limited, and injury images require consent, authorized retrieval and time-limited retention. These controls improve the prototype’s security and privacy posture, although a real deployment would still require formal security assessment and compliance review under Ghana’s Data Protection Act, 2012 (Act 843) (Republic of Ghana, 2012)."
)
add_para(
    "AIMEA achieved its software-development objectives within the defined prototype scope. It should, however, remain an informational and decision-support platform. AI output is not a diagnosis, mapped facilities may be incomplete, and an SOS or ambulance-request record does not dispatch emergency services. Responsible deployment therefore depends on clear warnings, clinical governance, verified institutional integration and continued direction to Ghana’s recognized emergency numbers."
)

doc.add_heading("5.3 Recommendations", level=1)
recommendations = [
    ("Conduct institutional pilot deployment.", "The system should first be deployed in a controlled university clinic, health centre or partner institution where usage can be monitored and feedback can be collected without representing the prototype as a national emergency platform."),
    ("Establish formal emergency-service integration.", "Any future dispatch feature should be developed only through agreements with the Ghana National Ambulance Service and other authorized emergency institutions, with acknowledgement, status tracking and fail-safe communication."),
    ("Undertake clinical and ethical review.", "Medical professionals should review prompts, fallback guidance, escalation rules and image-analysis presentation. The system should follow recognized AI-for-health governance principles (World Health Organization, 2021a)."),
    ("Strengthen production security.", "Future deployment should introduce multi-factor administrator authentication, centralized rate limiting, secure cookies or hardened token storage, encryption review, penetration testing, dependency scanning and comprehensive audit logs."),
    ("Implement managed backup and recovery.", "MongoDB backup schedules, tested restoration procedures, disaster-recovery documentation and monitored retention policies should be configured for non-temporary records."),
    ("Move medical images to encrypted object storage.", "At production scale, images should be stored in a dedicated encrypted storage service using short-lived signed access, malware inspection and independently audited retention controls."),
    ("Develop native or progressive mobile support.", "A mobile application or progressive web application should provide camera integration, low-bandwidth operation, clearer location permissions, push notifications and offline access to verified emergency information."),
    ("Expand localization and accessibility.", "Future versions should support additional Ghanaian languages, screen-reader testing, keyboard navigation, larger emergency controls, reduced-motion preferences and WCAG-based accessibility review."),
    ("Enhance reporting and analytics.", "Administrators should receive date filters, trend charts, exportable reports, privacy-preserving aggregates and clear separation between platform activity and medical outcomes."),
    ("Introduce comprehensive automated testing.", "Unit, API, database-integration and browser end-to-end tests should be added to continuous integration, alongside performance, resilience and security test environments."),
]
for lead, body in recommendations:
    add_para(f"{lead} {body}", lead)

doc.add_heading("5.4 Contribution of the Study", level=1)
contributions = [
    "A documented application of systems analysis, three-tier client–server architecture, data-flow modelling, document-database design and iterative prototyping to an AI-supported health-information problem.",
    "A Ghana-localized prototype that combines local emergency numbers, preliminary AI assistance, open mapping services and administrative monitoring while preserving the boundary between information and authorized emergency response.",
    "A privacy-conscious injury-image workflow combining client-side resizing, format validation, explicit consent, protected binary storage, authorized review, deliberate deletion and automatic expiry.",
    "A modular software foundation in which authentication, AI, maps, database access, emergency logging and administration can be maintained or extended independently.",
    "Supporting diagrams, requirements, test cases, screenshots and documentation that can guide future academic research and software-development projects.",
]
for item in contributions:
    bullet(item)

doc.add_heading("5.5 Suggestions for Further Work", level=1)
further_work = [
    "Conduct a formally approved usability study involving students, members of the public, clinicians and emergency personnel, using defined tasks and validated questionnaires.",
    "Develop and evaluate Twi, Ga, Ewe and other relevant language interfaces, including speech-to-text and text-to-speech support for users with limited literacy or mobility.",
    "Investigate clinically reviewed triage rules that complement, rather than rely entirely on, generative AI output.",
    "Implement a progressive web application with offline emergency numbers, cached first-aid content and background synchronization when connectivity returns.",
    "Integrate verified healthcare-facility registries and real-time service information where authorized data sources become available.",
    "Research privacy-preserving analytics and anonymization methods for aggregate emergency trends without exposing personal medical information.",
    "Introduce role-based administration with separate privileges for support staff, technical administrators, clinical reviewers and auditors.",
    "Evaluate encrypted cloud object storage, key management, signed URLs and automatic redaction for sensitive image workflows.",
    "Perform controlled load testing and compare single-server, clustered and serverless deployment models under realistic text and image workloads.",
    "Develop continuous-integration pipelines that execute automated tests, linting, dependency checks and deployment validation for every approved change.",
]
for item in further_work:
    bullet(item)

doc.add_page_break()
doc.add_heading("REFERENCES", level=1)
references = [
    "Ada Health. (n.d.). Ada: Check your health. https://ada.com/",
    "Davis, F. D. (1989). Perceived usefulness, perceived ease of use, and user acceptance of information technology. MIS Quarterly, 13(3), 319–340. https://doi.org/10.2307/249008",
    "Express.js. (n.d.). Express web framework documentation. https://expressjs.com/",
    "Ghana National Ambulance Service. (n.d.). National Ambulance Service. https://nas.gov.gh/",
    "International Organization for Standardization. (2019). Ergonomics of human-system interaction—Part 210: Human-centred design for interactive systems (ISO Standard No. 9241-210:2019). https://www.iso.org/standard/77520.html",
    "Laranjo, L., Dunn, A. G., Tong, H. L., Kocaballi, A. B., Chen, J., Bashir, R., Surian, D., Gallego, B., Magrabi, F., Lau, A. Y. S., & Coiera, E. (2018). Conversational agents in healthcare: A systematic review. Journal of the American Medical Informatics Association, 25(9), 1248–1258. https://doi.org/10.1093/jamia/ocy072",
    "Milne-Ives, M., de Cock, C., Lim, E., Shehadeh, M. H., de Pennington, N., Mole, G., Normando, E., & Meinert, E. (2020). The effectiveness of artificial intelligence conversational agents in health care: Systematic review. Journal of Medical Internet Research, 22(10), e20346. https://doi.org/10.2196/20346",
    "MongoDB, Inc. (n.d.-a). MongoDB Node.js driver documentation. https://www.mongodb.com/docs/drivers/node/current/",
    "MongoDB, Inc. (n.d.-b). TTL indexes. https://www.mongodb.com/docs/manual/core/index-ttl/",
    "National Health Service. (n.d.). 111 online. https://111.nhs.uk/",
    "Node.js. (n.d.). Node.js documentation. https://nodejs.org/docs/latest/api/",
    "OpenAI. (n.d.). OpenAI API documentation. https://platform.openai.com/docs/",
    "OpenStreetMap Foundation. (n.d.). Nominatim usage policy. https://operations.osmfoundation.org/policies/nominatim/",
    "OpenStreetMap Wiki contributors. (n.d.). Overpass API. OpenStreetMap Wiki. https://wiki.openstreetmap.org/wiki/Overpass_API",
    "Pressman, R. S., & Maxim, B. R. (2020). Software engineering: A practitioner’s approach (9th ed.). McGraw-Hill Education.",
    "Republic of Ghana. (2012). Data Protection Act, 2012 (Act 843). Government of Ghana.",
    "von Bertalanffy, L. (1968). General system theory: Foundations, development, applications. George Braziller.",
    "WebMD LLC. (n.d.). Symptom checker. https://symptoms.webmd.com/",
    "World Health Organization. (2021a). Ethics and governance of artificial intelligence for health: WHO guidance. https://www.who.int/publications/i/item/9789240029200",
    "World Health Organization. (2021b). Global strategy on digital health 2020–2025. https://www.who.int/publications/i/item/9789240020924",
]
for ref in references:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1.27)
    p.paragraph_format.first_line_indent = Cm(-1.27)
    p.paragraph_format.line_spacing = 1.5
    p.add_run(ref)

doc.add_page_break()
doc.add_heading("APPENDICES", level=1)

doc.add_heading("Appendix A: System Interface Screenshots", level=2)
add_para(
    "The complete screenshot set is stored in the project’s screenshots directory. The principal interfaces are listed below; selected figures are also presented in Section 4.4."
)
appendix_screens = [
    ("01-home.png", "Public home page"),
    ("02-sign-in.png", "User authentication page"),
    ("03-emergency.png", "Emergency and hospital-search page"),
    ("04-contact.png", "Ghana-localized contact page"),
    ("05-ai-chat.png", "Authenticated AI chat"),
    ("06-user-dashboard.png", "User dashboard"),
    ("07-admin-sign-in.png", "Administrator authentication"),
    ("08-admin-dashboard.png", "Administrator dashboard; sensitive medical content must be redacted before external use"),
]
add_table(["File", "Interface"], appendix_screens, [6, 10], 9, "System Screenshot Inventory")

doc.add_heading("Appendix B: Detailed Test Cases", level=2)
appendix_tests = [
    ("AT01", "Registration", "Use a new email and valid password", "Submit registration form", "Account and session are created"),
    ("AT02", "Duplicate registration", "Existing email", "Submit registration form", "Conflict response is displayed"),
    ("AT03", "Session expiry", "Expired user session exists", "Open a protected route", "Request is rejected and sign-in is required"),
    ("AT04", "Maintenance mode", "Administrator enables maintenance", "Call a normal API route", "503 maintenance response is returned"),
    ("AT05", "Image authorization", "No administrator token", "Request upload image endpoint", "401 response; image is not returned"),
    ("AT06", "Image retention", "Upload has expired", "MongoDB TTL monitor executes", "Upload document is automatically removed"),
    ("AT07", "Contact processing", "Unread contact exists", "Administrator marks it read", "Status changes to read"),
    ("AT08", "Hospital radius", "Valid coordinates and radius", "Search hospitals", "Sorted results within bounded radius"),
]
add_table(["ID", "Area", "Precondition", "Action", "Expected Result"], appendix_tests, [1.5, 3, 4, 3.5, 4], 8, "Detailed Appendix Test Cases")

doc.add_heading("Appendix C: Selected API Endpoints", level=2)
api_rows = [
    ("GET", "/api/health", "Public", "Return service and integration readiness."),
    ("POST", "/api/auth/register", "Public/rate-limited", "Register a user and issue a session."),
    ("POST", "/api/auth/login", "Public/rate-limited", "Authenticate a user."),
    ("GET", "/api/auth/me", "Bearer token", "Return the current user."),
    ("PATCH", "/api/auth/profile", "User", "Update username or password."),
    ("POST", "/api/chat", "User/rate-limited", "Submit text and optional consented image."),
    ("GET", "/api/hospitals", "Public", "Find nearby hospitals and clinics."),
    ("POST", "/api/emergency/sos", "Feature-enabled/rate-limited", "Record an SOS event."),
    ("POST", "/api/contact", "Public/rate-limited", "Store a contact message."),
    ("POST", "/api/admin/login", "Public/rate-limited", "Authenticate an administrator."),
    ("GET", "/api/admin/overview", "Administrator", "Return health, activity and counters."),
    ("GET", "/api/admin/uploads", "Administrator", "List medical-image metadata."),
    ("GET", "/api/admin/uploads/:id/image", "Administrator", "Retrieve a protected image."),
    ("DELETE", "/api/admin/uploads/:id", "Administrator", "Permanently delete an upload."),
]
add_table(["Method", "Endpoint", "Access", "Purpose"], api_rows, [2, 6, 3.5, 5], 8, "Selected REST API Endpoints")

doc.add_heading("Appendix D: Condensed User Manual", level=2)
manual_steps = [
    "Open the AIMEA home page in a modern browser.",
    "Select Sign In and either authenticate or create a user account.",
    "Open AI Chat to describe symptoms. For an injury photograph, choose Upload injury photo, verify the preview, read and accept the consent notice, and submit the message.",
    "Use the Emergency page to view Ghana emergency contacts, obtain location information, select symptoms or find nearby hospitals.",
    "Call 112 for a general emergency or 193 for an ambulance when immediate professional help is required. Do not rely on an AIMEA event record as dispatch confirmation.",
    "Open Dashboard to review available information or update the profile.",
    "Use Contact to submit a non-emergency support enquiry.",
    "Administrators should open /admin, authenticate, review operational data, process contacts, manage settings and review or delete consented images.",
]
for step in manual_steps:
    number_item(step)

doc.add_heading("Appendix E: Database Collection Summary", level=2)
appendix_db = [
    ("users", "Registered identities and salted password hashes", "Retained until account-management policy removes record"),
    ("user_sessions", "User bearer sessions", "Seven-day expiry/TTL"),
    ("admin_sessions", "Administrator bearer sessions", "Short administrative expiry/TTL"),
    ("platform", "Settings and aggregate counters", "Persistent singleton"),
    ("activity_log", "Bounded operational events", "Application limits retained events"),
    ("contact_messages", "Support enquiries", "Administrative retention policy"),
    ("chat_uploads", "Consented injury images and context", "Configurable TTL; default 30 days"),
]
add_table(["Collection", "Purpose", "Retention"], appendix_db, [4, 7, 5], 9, "Database Collection and Retention Summary")

doc.add_heading("Appendix F: Indicative Project Schedule", level=2)
schedule = [
    ("1", "Problem definition and requirement gathering", "Scope and initial requirements"),
    ("2", "Interface prototype and navigation", "Public SPA shell"),
    ("3", "Database and user authentication", "Accounts and sessions"),
    ("4", "AI chat and safety prompting", "Text guidance workflow"),
    ("5", "Emergency, geolocation and hospitals", "Localized emergency module"),
    ("6", "User dashboard and contact module", "Protected user functions"),
    ("7", "Administrator dashboard", "Monitoring and settings"),
    ("8", "Image upload and privacy controls", "Consent, storage, TTL and review"),
    ("9", "Testing, corrections and Ghana localization", "Verified integrated prototype"),
    ("10", "Documentation and final presentation", "Report, figures and screenshots"),
]
add_table(["Iteration", "Main Activity", "Deliverable"], schedule, [2, 8, 6], 9, "Indicative Project Schedule")

output = OUT / "AIMEA_Final_Report_With_Generated_Lists.docx"
doc.save(output)
print(f"Created: {output}")
