#!/usr/bin/env python3
"""Generates the ZIP 11 Deriver user guide PDF."""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER

OUTPUT = "ZIP11_User_Guide.pdf"

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
USPS_BLUE  = colors.HexColor("#004B87")
USPS_RED   = colors.HexColor("#DA291C")
LIGHT_GREY = colors.HexColor("#F2F2F2")
MID_GREY   = colors.HexColor("#CCCCCC")
CODE_BG    = colors.HexColor("#1E1E1E")
CODE_FG    = colors.HexColor("#D4D4D4")

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
base = getSampleStyleSheet()

def _style(name, parent="Normal", **kw):
    s = ParagraphStyle(name, parent=base[parent], **kw)
    return s

title_style = _style(
    "DocTitle", "Title",
    fontSize=24, textColor=USPS_BLUE,
    spaceAfter=4, alignment=TA_CENTER,
)
subtitle_style = _style(
    "DocSubtitle", "Normal",
    fontSize=12, textColor=USPS_RED,
    spaceAfter=2, alignment=TA_CENTER,
)
h1_style = _style(
    "H1", "Heading1",
    fontSize=14, textColor=USPS_BLUE,
    spaceBefore=14, spaceAfter=4,
    borderPad=2,
)
h2_style = _style(
    "H2", "Heading2",
    fontSize=11, textColor=USPS_BLUE,
    spaceBefore=10, spaceAfter=3,
)
body_style = _style(
    "Body", "Normal",
    fontSize=10, leading=15, spaceAfter=6,
)
bullet_style = _style(
    "Bullet", "Normal",
    fontSize=10, leading=14, spaceAfter=3,
    leftIndent=16, bulletIndent=6,
)
note_style = _style(
    "Note", "Normal",
    fontSize=9, leading=13, textColor=colors.HexColor("#555555"),
    leftIndent=12, spaceAfter=6,
)
code_style = _style(
    "Code", "Code",
    fontSize=8.5, leading=13, textColor=CODE_FG,
    backColor=CODE_BG,
    leftIndent=10, rightIndent=10,
    spaceBefore=4, spaceAfter=4,
    borderPad=6,
)
label_style = _style(
    "Label", "Normal",
    fontSize=9, textColor=colors.white,
    alignment=TA_CENTER,
)


def hr():
    return HRFlowable(width="100%", thickness=1,
                      color=MID_GREY, spaceAfter=6, spaceBefore=4)


def h1(text):
    return Paragraph(text, h1_style)


def h2(text):
    return Paragraph(text, h2_style)


def body(text):
    return Paragraph(text, body_style)


def bullet(text):
    return Paragraph(f"• &nbsp; {text}", bullet_style)


def note(text):
    return Paragraph(f"<i>Note: {text}</i>", note_style)


def code(text):
    # Escape XML special chars, preserve newlines as <br/>
    safe = (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\n", "<br/>"))
    return Paragraph(safe, code_style)


def section_break():
    return Spacer(1, 0.18 * inch)


# ---------------------------------------------------------------------------
# Table helpers
# ---------------------------------------------------------------------------

def two_col_table(rows, col_widths=(2.1 * inch, 4.1 * inch)):
    header_bg = USPS_BLUE
    t = Table(rows, colWidths=col_widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR",   (0, 0), (-1, 0), colors.white),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("LEADING",     (0, 0), (-1, -1), 13),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GREY]),
        ("GRID",        (0, 0), (-1, -1), 0.4, MID_GREY),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",(0, 0), (-1, -1), 6),
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0,0), (-1, -1), 4),
    ]))
    return t


# ---------------------------------------------------------------------------
# Document content
# ---------------------------------------------------------------------------

def build_story():
    S = []

    # ── Cover ──────────────────────────────────────────────────────────────
    S += [
        Spacer(1, 0.3 * inch),
        Paragraph("ZIP 11 Deriver", title_style),
        Paragraph("User Guide", subtitle_style),
        Spacer(1, 0.1 * inch),
        HRFlowable(width="60%", thickness=2, color=USPS_RED,
                   hAlign="CENTER", spaceAfter=10),
        body("Derives <b>ZIP+4</b> (9-digit) and <b>ZIP 11</b> "
             "(11-digit USPS Delivery Point Barcode) from street addresses "
             "stored in a CSV file, using the <b>USPS Addresses v3 API</b>."),
        Spacer(1, 0.1 * inch),
    ]

    # ── 1. Background ──────────────────────────────────────────────────────
    S += [hr(), h1("1.  Background"), section_break()]
    S += [body(
        "The <b>ZIP 11</b> barcode is the 11-digit number printed as the "
        "POSTNET barcode on USPS mail pieces. It encodes:"
    )]
    zip11_rows = [
        ["Digits", "Field", "Example"],
        ["1–5",    "ZIP Code",        "10118"],
        ["6–9",    "ZIP+4 add-on",    "3604"],
        ["10–11",  "Delivery Point",  "50"],
        ["12",     "Check Digit",     "9"],
    ]
    # Fix: zip11 is 12 digits total (5+4+2+1), but the *barcode identifier*
    # is often called ZIP 11 referring to 5+4+2 = 11 significant digits
    # before the check digit. The full barcode string stored in the output
    # column is 12 characters including the check digit.
    S += [
        Spacer(1, 0.05 * inch),
        two_col_table(
            [[Paragraph(r[0], base["Normal"]),
              Paragraph(f"<b>{r[1]}</b>" if i == 0 else r[1], base["Normal"]),
              Paragraph(r[2], base["Normal"])]
             for i, r in enumerate(zip11_rows)],
            col_widths=[0.9*inch, 2.5*inch, 1.5*inch],
        ),
        Spacer(1, 0.1 * inch),
        note("The output column zip11 contains all 12 characters "
             "(5 + 4 + 2 + check digit). The term 'ZIP 11' refers to the "
             "11 meaningful digits before the check digit."),
    ]

    # ── 2. Prerequisites ────────────────────────────────────────────────────
    S += [hr(), h1("2.  Prerequisites"), section_break()]
    S += [
        h2("Python"),
        bullet("Python 3.10 or later"),
        bullet("requests library — install with:"),
        code("pip3 install requests"),
        Spacer(1, 0.08 * inch),
        h2("USPS API Credentials"),
        body("The script uses the <b>USPS Addresses v3 API</b> "
             "(the Web Tools API was retired January 25, 2026). "
             "Free registration is required:"),
        bullet('Go to <b>https://developers.usps.com/getting-started</b>'),
        bullet("Create an account and register a new application."),
        bullet("Copy the <b>Consumer Key</b> (client ID) and "
               "<b>Consumer Secret</b>."),
        note("The free tier allows 60 requests per hour. "
             "Contact USPS to request a higher quota for large files."),
    ]

    # ── 3. Input CSV Format ─────────────────────────────────────────────────
    S += [hr(), h1("3.  Input CSV Format"), section_break()]
    S += [
        body("The script auto-detects column names (case-insensitive). "
             "Only <b>address1</b>, <b>city</b>, and <b>state</b> are required."),
        Spacer(1, 0.06 * inch),
    ]
    col_rows = [
        ["Field",        "Required", "Accepted Column Names",                          "Example"],
        ["Street line 1","Yes",      "address1, street, street_address, addr",         "350 Fifth Ave"],
        ["Street line 2","No",       "address2, apt, suite, unit, addr2",              "Suite 6402"],
        ["City",         "Yes",      "city, town, municipality",                       "New York"],
        ["State",        "Yes",      "state, st, state_code",                          "NY"],
        ["5-digit ZIP",  "No*",      "zip5, zip, zipcode, zip_code, postal_code",      "10118"],
    ]
    S += [
        two_col_table(
            [[Paragraph(f"<b>{c}</b>" if i == 0 else c, base["Normal"])
              for c in row]
             for i, row in enumerate(col_rows)],
            col_widths=[1.1*inch, 0.75*inch, 2.3*inch, 1.3*inch],
        ),
        Spacer(1, 0.06 * inch),
        note("* Providing ZIP5 is optional but improves accuracy for "
             "ambiguous city/state combinations."),
        Spacer(1, 0.08 * inch),
        h2("Example input.csv"),
        code(
            "address1,address2,city,state,zip5\n"
            "1600 Pennsylvania Ave NW,,Washington,DC,20500\n"
            "350 Fifth Ave,Suite 6402,New York,NY,10118\n"
            "11 Wall St,,New York,NY,"
        ),
    ]

    # ── 4. Running the Script ───────────────────────────────────────────────
    S += [hr(), h1("4.  Running the Script"), section_break()]
    S += [
        h2("Option A — Environment variables (recommended)"),
        code(
            "export USPS_CLIENT_ID=your_consumer_key\n"
            "export USPS_CLIENT_SECRET=your_consumer_secret\n\n"
            "python3 zip11.py input.csv output.csv"
        ),
        Spacer(1, 0.08 * inch),
        h2("Option B — Command-line flags"),
        code(
            "python3 zip11.py \\\n"
            "    --client-id YOUR_CONSUMER_KEY \\\n"
            "    --client-secret YOUR_CONSUMER_SECRET \\\n"
            "    input.csv output.csv"
        ),
        Spacer(1, 0.08 * inch),
        h2("Option C — Test environment (validate credentials first)"),
        code(
            "python3 zip11.py --test \\\n"
            "    --client-id YOUR_KEY --client-secret YOUR_SECRET \\\n"
            "    input.csv output.csv"
        ),
        Spacer(1, 0.06 * inch),
        body("The <b>--test</b> flag routes requests to "
             "<b>apis-tem.usps.com</b> instead of the production endpoint. "
             "Use this to verify credentials before processing real data."),
    ]

    # ── 5. All CLI Options ──────────────────────────────────────────────────
    S += [hr(), h1("5.  Command-Line Reference"), section_break()]
    opt_rows = [
        ["Option",                       "Env Variable",          "Description"],
        ["input  (positional)",          "—",                     "Path to input CSV file"],
        ["output  (positional)",         "—",                     "Path for output CSV file"],
        ["-i / --client-id",             "USPS_CLIENT_ID",        "USPS Consumer Key"],
        ["-s / --client-secret",         "USPS_CLIENT_SECRET",    "USPS Consumer Secret"],
        ["-t / --test",                  "—",                     "Use test environment"],
        ["-q / --quiet",                 "—",                     "Suppress per-row output"],
        ["-h / --help",                  "—",                     "Show help and exit"],
    ]
    S += [
        two_col_table(
            [[Paragraph(f"<b>{c}</b>" if i == 0 else c, base["Normal"])
              for c in row]
             for i, row in enumerate(opt_rows)],
            col_widths=[1.7*inch, 1.8*inch, 2.9*inch],
        ),
    ]

    # ── 6. Output Columns ───────────────────────────────────────────────────
    S += [hr(), h1("6.  Output Columns"), section_break()]
    S += [body(
        "All original columns are preserved. The following columns are "
        "appended (or updated if already present):"
    )]
    out_rows = [
        ["Column",           "Example",         "Description"],
        ["zip5",             "10118",            "USPS-confirmed 5-digit ZIP"],
        ["zip4",             "3604",             "4-digit ZIP+4 add-on code"],
        ["zip9",             "10118-3604",       "Combined ZIP+4 (human-readable)"],
        ["delivery_point",   "50",               "2-digit delivery point"],
        ["check_digit",      "9",                "Computed POSTNET check digit"],
        ["zip11",            "101183604509",     "Full 12-char barcode string"],
        ["usps_address1",    "350 5TH AVE",      "USPS-standardized street"],
        ["usps_address2",    "STE 6402",         "USPS-standardized secondary"],
        ["usps_city",        "NEW YORK",         "USPS-standardized city"],
        ["usps_state",       "NY",               "USPS-standardized state"],
        ["dpv_confirmation", "Y",                "Y=confirmed, S=partial, D=vacant, N=no match"],
        ["carrier_route",    "C036",             "Carrier route code"],
        ["vacant",           "N",                "Y if address is vacant"],
        ["business",         "Y",                "Y if commercial address"],
        ["usps_error",       "",                 "Error message if lookup failed"],
    ]
    S += [
        two_col_table(
            [[Paragraph(f"<b>{c}</b>" if i == 0 else c, base["Normal"])
              for c in row]
             for i, row in enumerate(out_rows)],
            col_widths=[1.4*inch, 1.5*inch, 3.5*inch],
        ),
    ]

    # ── 7. Rate Limits ──────────────────────────────────────────────────────
    S += [hr(), h1("7.  Rate Limits & Large Files"), section_break()]
    S += [
        body("The USPS free tier allows <b>60 requests per hour</b>. "
             "The script inserts a 1.1-second delay between each address "
             "lookup, which keeps throughput just under this limit."),
        Spacer(1, 0.04 * inch),
        body("For larger files:"),
        bullet("Request a higher quota via "
               "<b>https://emailus.usps.com/s/usps-APIs</b> — "
               "select <i>Onboarding</i> and <i>API Onboarding/Upgrade</i>."),
        bullet("Once approved, reduce <b>RATE_LIMIT_DELAY</b> at the top of "
               "<b>zip11.py</b> accordingly."),
        bullet("If you receive a <b>429 Too Many Requests</b> error, "
               "increase RATE_LIMIT_DELAY."),
        Spacer(1, 0.04 * inch),
        body("Estimated processing times at default settings:"),
        two_col_table(
            [["Row count", "Approximate time"],
             ["100 rows",  "~2 minutes"],
             ["500 rows",  "~10 minutes"],
             ["1,000 rows","~18 minutes"],
             ["5,000 rows","~1.5 hours (requires higher quota)"]],
            col_widths=[2.0*inch, 3.5*inch],
        ),
    ]

    # ── 8. Troubleshooting ──────────────────────────────────────────────────
    S += [hr(), h1("8.  Troubleshooting"), section_break()]
    trouble_rows = [
        ["Error / Symptom",                 "Likely Cause & Fix"],
        ["HTTP 401 Unauthorized",
         "Invalid or expired credentials. Verify Consumer Key and Secret "
         "in the USPS Developer Portal."],
        ["HTTP 429 Too Many Requests",
         "Rate limit exceeded. Increase RATE_LIMIT_DELAY in zip11.py, "
         "or request a higher quota from USPS."],
        ["Token request failed",
         "Network issue or incorrect base URL. Try --test to confirm "
         "credentials work in the test environment."],
        ["Could not find required column(s)",
         "Column headers don't match any known alias. Rename headers "
         "to address1/city/state or see Section 3 for all accepted names."],
        ["zip11 is empty but no error",
         "USPS returned ZIP5/ZIP4 but no delivery_point. "
         "The address exists but may be a PO Box, rural route, or "
         "non-standard location without a delivery point code."],
        ["usps_error: Address Not Found",
         "Address could not be matched. Verify spelling, city, and state. "
         "Adding a zip5 column often resolves ambiguous matches."],
    ]
    S += [
        two_col_table(
            [[Paragraph(f"<b>{c}</b>" if i == 0 else c, base["Normal"])
              for c in row]
             for i, row in enumerate(trouble_rows)],
            col_widths=[2.0*inch, 4.4*inch],
        ),
    ]

    # ── 9. Resources ────────────────────────────────────────────────────────
    S += [hr(), h1("9.  Resources"), section_break()]
    S += [
        bullet("USPS Developer Portal: <b>https://developers.usps.com</b>"),
        bullet("Getting Started: <b>https://developers.usps.com/getting-started</b>"),
        bullet("Addresses v3 API docs: <b>https://developers.usps.com/addressesv3</b>"),
        bullet("Request higher quota: <b>https://emailus.usps.com/s/usps-APIs</b>"),
        bullet("Migration guide: <b>https://postalpro.usps.com/node/14807</b>"),
        Spacer(1, 0.2 * inch),
        HRFlowable(width="100%", thickness=0.5, color=MID_GREY, spaceAfter=6),
        Paragraph(
            "ZIP 11 Deriver &nbsp;|&nbsp; uses USPS Addresses v3 API &nbsp;|&nbsp; "
            "USPS Web Tools retired January 25, 2026",
            _style("Footer", fontSize=8, textColor=colors.grey,
                   alignment=TA_CENTER),
        ),
    ]

    return S


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def main():
    doc = SimpleDocTemplate(
        OUTPUT,
        pagesize=letter,
        leftMargin=0.85 * inch,
        rightMargin=0.85 * inch,
        topMargin=0.85 * inch,
        bottomMargin=0.85 * inch,
        title="ZIP 11 Deriver — User Guide",
        author="ZIP 11 Deriver",
        subject="Instructions for deriving USPS ZIP+4 / ZIP 11 from a CSV",
    )
    doc.build(build_story())
    print(f"PDF created: {OUTPUT}")


if __name__ == "__main__":
    main()
