import html
import json
import re
import textwrap

import pandas as pd
import streamlit as st

from app.frontend.api_client import (
    start_analysis,
    get_analysis_status,
    submit_review,
)


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Procure AI",
    page_icon="\u25c8",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =====================================================
# SESSION STATE
# =====================================================

if "thread_id" not in st.session_state:
    st.session_state.thread_id = None

if "analysis_job" not in st.session_state:
    st.session_state.analysis_job = None


# =====================================================
# STYLING
# =====================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

    :root {
        --bg: #080e19;
        --surface: #0f1a2b;
        --surface-2: #131f33;
        --line: #26364b;
        --line-soft: #1c2b3f;
        --text: #e8eef7;
        --muted: #91a0b5;
        --faint: #66768d;
        --accent: #20b9a9;
        --accent-deep: #087f78;
        --good: #53dfb3;
        --bad: #ff8c9b;
        --warn: #f5c66d;
        --info: #9ebcff;
    }

    .stApp {
        background:
            radial-gradient(circle at 8% -5%, #123340 0, transparent 32%),
            radial-gradient(circle at 95% 0%, #17203a 0, transparent 28%),
            var(--bg);
        color: var(--text);
        font-family: 'DM Sans', sans-serif;
    }

    header[data-testid="stHeader"] { background: transparent; }
    [data-testid="stSidebar"] { display: none; }
    footer { visibility: hidden; }

    .block-container {
        max-width: 1280px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3, h4 {
        font-family: 'Space Grotesk', sans-serif !important;
        color: #edf3fb !important;
        letter-spacing: -0.01em;
    }

    /* ---------- Brand ---------- */
    .brand-row { display:flex; align-items:center; gap:14px; margin-bottom:4px; }
    .brand-mark {
        width:40px; height:40px; border-radius:11px;
        background: linear-gradient(135deg, #20b9a9, #2a6fdb);
        display:flex; align-items:center; justify-content:center;
        color:#fff; font-size:20px; font-weight:700;
        box-shadow: 0 6px 20px rgba(32,185,169,.25);
    }
    .brand {
        font-family:'Space Grotesk',sans-serif; font-size:30px;
        font-weight:700; color:#f2f6fc; line-height:1;
    }
    .subtitle { color: var(--muted); font-size:14px; margin: 6px 0 22px 54px; }

    /* ---------- Stepper ---------- */
    .stepper { display:flex; align-items:center; margin: 4px 0 30px; }
    .step { display:flex; align-items:center; gap:10px; flex:1; min-width:0; }
    .step:last-child { flex:0 0 auto; }
    .step:not(:last-child)::after {
        content:""; flex:1; height:2px; margin:0 14px;
        background: var(--line); border-radius:2px;
    }
    .step.done:not(:last-child)::after { background: var(--accent-deep); }
    .dot {
        width:30px; height:30px; flex:0 0 30px; border-radius:50%;
        display:flex; align-items:center; justify-content:center;
        font-size:13px; font-weight:700;
        border:2px solid var(--line); color: var(--faint); background: var(--surface);
    }
    .step.done .dot { background: var(--accent-deep); border-color: var(--accent); color:#fff; }
    .step.active .dot {
        border-color: var(--accent); color: var(--accent);
        box-shadow: 0 0 0 5px rgba(32,185,169,.15);
    }
    .step.error .dot { border-color:#713342; color: var(--bad); background:#3a2029; }
    .step-text { line-height:1.2; min-width:0; }
    .step-name { font-size:13px; font-weight:600; color: var(--faint); white-space:nowrap; }
    .step-hint { font-size:11px; color: var(--faint); white-space:nowrap; }
    .step.done .step-name, .step.active .step-name { color: var(--text); }
    .step.active .step-hint { color: var(--accent); }
    @media (max-width: 820px) { .step-hint, .step-name { display:none; } }

    /* ---------- Section headings ---------- */
    .section-wrap { display:flex; gap:12px; align-items:flex-start; margin: 6px 0 14px; }
    .section-num {
        width:26px; height:26px; flex:0 0 26px; border-radius:8px;
        background: var(--surface-2); border:1px solid var(--line);
        color: var(--accent); font-size:12px; font-weight:700;
        display:flex; align-items:center; justify-content:center; margin-top:2px;
    }
    .section-title {
        font-family:'Space Grotesk',sans-serif; font-size:21px;
        font-weight:700; color:#edf3fb; line-height:1.2;
    }
    .section-description { color: var(--muted); font-size:13px; margin-top:3px; }

    /* ---------- Cards ---------- */
    .status-card {
        display:flex; gap:14px; align-items:center;
        border-radius:12px; padding:14px 16px; border:1px solid var(--line);
        background: linear-gradient(145deg, #111d2e, #0d1726);
    }
    .status-card .icon {
        width:34px; height:34px; border-radius:10px; flex:0 0 34px;
        display:flex; align-items:center; justify-content:center; font-size:16px;
    }
    .status-card .title { font-weight:600; font-size:14px; color: var(--text); }
    .status-card .desc { font-size:12.5px; color: var(--muted); margin-top:2px; }
    .status-card.s-neutral .icon { background:#1b2c42; color: var(--info); }
    .status-card.s-warn { border-color:#76602d; }
    .status-card.s-warn .icon { background:#3a3020; color: var(--warn); }
    .status-card.s-good { border-color:#1d6957; }
    .status-card.s-good .icon { background:#12362f; color: var(--good); }
    .status-card.s-bad { border-color:#713342; }
    .status-card.s-bad .icon { background:#3a2029; color: var(--bad); }

    .metric-card {
        background: linear-gradient(145deg, #111d2e, #0d1726);
        border:1px solid var(--line); border-radius:12px; padding:14px 16px;
        border-top:3px solid var(--line);
    }
    .metric-card.m-total { border-top-color:#344d70; }
    .metric-card.m-pass { border-top-color: var(--good); }
    .metric-card.m-fail { border-top-color: var(--bad); }
    .metric-card.m-unknown { border-top-color: var(--warn); }
    .metric-label { color: var(--muted); font-size:11px; text-transform:uppercase; letter-spacing:.06em; }
    .metric-value {
        color:#f2f6fc; font-family:'Space Grotesk',sans-serif;
        font-size:30px; font-weight:700; line-height:1.15;
    }

    .hero {
        border-radius:14px; padding:20px 22px; margin: 4px 0 16px;
        border:1px solid #1d6957;
        background: linear-gradient(120deg, rgba(8,127,120,.28), rgba(17,29,46,.9));
    }
    .hero .eyebrow { color: var(--good); font-size:11px; font-weight:700; letter-spacing:.1em; text-transform:uppercase; }
    .hero .name { font-family:'Space Grotesk',sans-serif; font-size:26px; font-weight:700; color:#f2f6fc; margin:4px 0; }
    .hero .meta { color: var(--muted); font-size:13px; }
    .hero.muted { border-color: var(--line); background: linear-gradient(145deg,#111d2e,#0d1726); }
    .hero.muted .eyebrow { color: var(--warn); }

    .vendor-card {
        display:flex; align-items:center; gap:16px;
        background: var(--surface); border:1px solid var(--line);
        border-radius:12px; padding:14px 16px; margin-bottom:10px;
    }
    .vendor-card.first { border-color:#1d6957; background: linear-gradient(120deg, rgba(8,127,120,.18), var(--surface)); }
    .rank {
        width:36px; height:36px; flex:0 0 36px; border-radius:10px;
        background: var(--surface-2); border:1px solid var(--line);
        display:flex; align-items:center; justify-content:center;
        font-family:'Space Grotesk',sans-serif; font-weight:700; color: var(--accent);
    }
    .vendor-card.first .rank { background: var(--accent-deep); color:#fff; border-color: var(--accent); }
    .vendor-main { flex:1; min-width:0; }
    .vendor-name { font-weight:600; font-size:15px; color: var(--text); }
    .vendor-sub { font-size:12px; color: var(--muted); margin-top:2px; }
    .vendor-price { text-align:right; }
    .vendor-price .amt { font-family:'Space Grotesk',sans-serif; font-size:19px; font-weight:700; color:#f2f6fc; }
    .vendor-price .lbl { font-size:11px; color: var(--faint); }

    .reason {
        border-left:3px solid var(--line); padding:6px 0 6px 12px;
        margin: 8px 0; font-size:13px; color: var(--text);
    }
    .reason.r-fail { border-left-color: var(--bad); }
    .reason.r-unknown { border-left-color: var(--warn); }
    .reason .tag { font-size:11px; color: var(--muted); }

    .locked {
        border:1px dashed var(--line); border-radius:12px; padding:22px;
        text-align:center; color: var(--faint); font-size:13px; background: rgba(15,26,43,.5);
    }
    .hint { color: var(--muted); font-size:12px; margin-top:6px; }

    /* ---------- Pills ---------- */
    .status { display:inline-block; border-radius:20px; padding:3px 10px; font-size:11px; font-weight:700; }
    .pass { color:#53dfb3; background:#12362f; border:1px solid #1d6957; }
    .fail { color:#ff8c9b; background:#3a2029; border:1px solid #713342; }
    .unknown { color:#f5c66d; background:#3a3020; border:1px solid #76602d; }
    .neutral { color:#9ebcff; background:#1b2c42; border:1px solid #344d70; }

    /* ---------- Streamlit widgets ---------- */
    div[data-testid="stFileUploader"] section {
        background: #0d1726; border:1.5px dashed #344a62; border-radius:12px;
        transition: border-color .15s, background .15s;
    }
    div[data-testid="stFileUploader"] section:hover { border-color: var(--accent); background:#0f1c2d; }

    div[data-testid="stExpander"] {
        background: var(--surface); border:1px solid var(--line); border-radius:12px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] { border-radius:12px; }

    .stButton button, .stDownloadButton button, .stFormSubmitButton button {
        border-radius:10px; min-height:42px; font-weight:600;
        transition: transform .1s, box-shadow .15s, background .15s;
    }
    .stButton button:hover:not(:disabled),
    .stDownloadButton button:hover:not(:disabled) { transform: translateY(-1px); }

    .stButton button[kind="primary"],
    .stButton button[data-testid="stBaseButton-primary"],
    .stFormSubmitButton button[kind="primary"] {
        background: linear-gradient(135deg, #0a928a, #087f78);
        border:1px solid var(--accent); color:#fff;
    }
    .stButton button[kind="primary"]:hover:not(:disabled),
    .stButton button[data-testid="stBaseButton-primary"]:hover:not(:disabled) {
        box-shadow: 0 6px 18px rgba(32,185,169,.28);
    }

    /* Disabled buttons must clearly look unavailable */
    .stButton button:disabled,
    .stDownloadButton button:disabled {
        background: #121c2b !important; color: #4d5c72 !important;
        border:1px solid #1f2d40 !important; cursor: not-allowed; box-shadow:none;
    }

    button[data-baseweb="tab"] { font-weight:600; }
    hr { border-color: var(--line); }
    </style>
    """,
    unsafe_allow_html=True,
)


# =====================================================
# HELPERS
# =====================================================

def esc(value):
    return html.escape(str(value)) if value is not None else ""


def get_job():
    return st.session_state.analysis_job or {}


def get_result():
    return get_job().get("result") or {}


def get_status():
    return get_job().get("status", "not_started")


def get_vendors():
    return (
        (get_result().get("final_result") or {}).get("vendors")
        or []
    )


def vendor_name(vendor):
    if isinstance(vendor, str):
        return vendor

    return (
        vendor.get("vendor_name")
        or vendor.get("name")
        or "Unknown vendor"
    )


def status_class(value):
    return {
        "Pass": "pass",
        "Fail": "fail",
        "Unknown": "unknown",
        "completed": "pass",
        "awaiting_review": "unknown",
        "processing": "neutral",
        "queued": "neutral",
        "failed": "fail",
    }.get(str(value), "neutral")


def status_badge(value):
    return f'<span class="status {status_class(value)}">{esc(value)}</span>'


def section_heading(title, description="", number=None):
    num = f'<div class="section-num">{number}</div>' if number else ""
    st.markdown(
        f'<div class="section-wrap">{num}<div>'
        f'<div class="section-title">{esc(title)}</div>'
        f'<div class="section-description">{esc(description)}</div>'
        f"</div></div>",
        unsafe_allow_html=True,
    )


def get_criteria(vendor):
    """Return each criterion once, including unresolved risk criteria."""
    compliance = vendor.get("compliance") or {}
    commercial = vendor.get("commercial") or {}
    risk = vendor.get("risk") or {}

    combined = (
        (compliance.get("criteria") or [])
        + (commercial.get("criteria") or [])
        + (risk.get("risk_criteria") or [])
    )

    unique = []
    seen = set()

    for item in combined:
        if not isinstance(item, dict):
            continue

        key = str(item.get("criterion", "")).strip().casefold()
        if key and key in seen:
            continue
        if key:
            seen.add(key)

        unique.append(item)

    return unique


def get_vendor_price(vendor):
    """Return a comparable numeric quotation, or None if unavailable."""
    commercial = vendor.get("commercial") or {}
    value = commercial.get("quotation_amount")

    if isinstance(value, bool) or value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    cleaned = re.sub(r"[^0-9.-]", "", str(value).replace(",", ""))
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def format_amount(vendor):
    price = get_vendor_price(vendor)
    if price is not None:
        return f"{price:,.2f}"
    raw = (vendor.get("commercial") or {}).get("quotation_amount")
    return str(raw) if raw not in (None, "") else "Not available"


def is_vendor_eligible(vendor):
    """Eligibility requires an overall Pass and no failed/unknown criteria."""
    if vendor.get("overall_status") != "Pass":
        return False

    return all(
        item.get("status") == "Pass"
        for item in get_criteria(vendor)
    )


def classify_vendors(result):
    """Separate eligible and excluded vendors using deterministic rules."""
    vendors = (
        (result.get("final_result") or {}).get("vendors")
        or []
    )

    eligible = [vendor for vendor in vendors if is_vendor_eligible(vendor)]
    excluded = [vendor for vendor in vendors if not is_vendor_eligible(vendor)]

    # Price is the sole ranking factor. Missing prices appear after known prices.
    eligible.sort(
        key=lambda vendor: (
            get_vendor_price(vendor) is None,
            get_vendor_price(vendor)
            if get_vendor_price(vendor) is not None
            else float("inf"),
            vendor_name(vendor).casefold(),
        )
    )

    return eligible, excluded


def get_exclusion_reasons(vendor):
    """Explain exclusion without presenting missing evidence as proven failure."""
    reasons = []

    for item in get_criteria(vendor):
        status = item.get("status")
        if status not in ("Fail", "Unknown"):
            continue

        criterion = item.get("criterion", "Unspecified criterion")
        reason = item.get("reason") or (
            "No detailed reason was provided by the evaluation."
        )

        sources = item.get("sources") or []
        declared_unavailable = any(
            isinstance(source, dict)
            and source.get("source_type") == "human_unavailable"
            for source in sources
        )

        if declared_unavailable:
            label = "Human-declared unavailable evidence"
        elif status == "Fail":
            label = "Failed requirement"
        else:
            label = "Unresolved / missing evidence"

        reasons.append({
            "criterion": criterion,
            "status": status,
            "classification": label,
            "reason": reason,
        })

    if not reasons and vendor.get("overall_status") != "Pass":
        reasons.append({
            "criterion": "Overall eligibility",
            "status": vendor.get("overall_status", "Unknown"),
            "classification": "Not eligible",
            "reason": (
                "The vendor did not receive an overall Pass for all "
                "mandatory procurement criteria."
            ),
        })

    return reasons


def build_report_data(result):
    """Build a clear, deterministic report payload for PDF and JSON exports."""
    eligible, excluded = classify_vendors(result)

    ranked_vendors = []
    for rank, vendor in enumerate(eligible, start=1):
        commercial = vendor.get("commercial") or {}
        ranked_vendors.append({
            "rank": rank,
            "vendor_name": vendor_name(vendor),
            "overall_status": vendor.get("overall_status", "Unknown"),
            "quotation_amount": commercial.get("quotation_amount"),
            "payment_terms": commercial.get("payment_terms"),
            "ranking_basis": "Lowest quoted price among eligible vendors",
            "criteria": get_criteria(vendor),
        })

    excluded_vendors = []
    for vendor in excluded:
        commercial = vendor.get("commercial") or {}
        excluded_vendors.append({
            "vendor_name": vendor_name(vendor),
            "overall_status": vendor.get("overall_status", "Unknown"),
            "quotation_amount": commercial.get("quotation_amount"),
            "payment_terms": commercial.get("payment_terms"),
            "exclusion_reasons": get_exclusion_reasons(vendor),
            "criteria": get_criteria(vendor),
        })

    requirements = (
        result.get("requirements") or {}
    ).get("requirements") or {}

    return {
        "report_title": "Procure AI - Procurement Decision Report",
        "eligibility_rule": (
            "A vendor is eligible only when its overall status is Pass "
            "and every evaluated criterion is Pass."
        ),
        "ranking_method": (
            "Eligible vendors are ranked by lowest quoted price. "
            "This is a price-based ranking, not a weighted quality score."
        ),
        "total_vendors": len(eligible) + len(excluded),
        "eligible_vendor_count": len(ranked_vendors),
        "excluded_vendor_count": len(excluded_vendors),
        "requirements": requirements,
        "eligible_vendors": ranked_vendors,
        "excluded_vendors": excluded_vendors,
        "decision_notice": (
            "This report is decision support only. It does not approve "
            "a vendor, authorize a purchase, or replace human review."
        ),
    }


def recommendation(vendor):
    if not is_vendor_eligible(vendor):
        reasons = get_exclusion_reasons(vendor)
        if reasons and all(
            reason["classification"] == "Unresolved / missing evidence"
            for reason in reasons
        ):
            return (
                "Not eligible at this stage: required evidence remains "
                "unresolved. Obtain and evaluate supporting evidence."
            )
        return (
            "Not eligible: one or more mandatory requirements failed "
            "or remain unresolved."
        )

    return (
        "Eligible for human consideration. Final selection should also "
        "consider delivery, payment terms, support, and business needs."
    )


def refresh_analysis():
    if not st.session_state.thread_id:
        return

    st.session_state.analysis_job = get_analysis_status(
        st.session_state.thread_id
    )


def reset_analysis():
    st.session_state.thread_id = None
    st.session_state.analysis_job = None


def build_pdf_report(result):
    """Create a readable PDF separating eligible and excluded vendors."""
    import pymupdf

    report = build_report_data(result)
    document = pymupdf.open()
    page = document.new_page()
    y = 48

    def new_page():
        nonlocal page, y
        page = document.new_page()
        y = 48

    def write_line(value="", size=9, gap=15, bold=False):
        nonlocal page, y

        # Helvetica has limited Unicode coverage; keep the PDF portable.
        value = str(value).replace("\u20b9", "INR ")
        value = value.encode("latin-1", "replace").decode("latin-1")
        wrapped = textwrap.wrap(value, width=105) or [""]

        for line in wrapped:
            if y > 790:
                new_page()

            page.insert_text(
                (45, y),
                line,
                fontsize=size,
                fontname="hebo" if bold else "helv",
            )
            y += gap

    def write_criteria(criteria):
        for item in criteria:
            criterion = item.get("criterion", "Criterion")
            status = item.get("status", "Unknown")
            write_line(f"- {criterion}: {status}", size=9, gap=13)

            required = item.get("required")
            actual = item.get("actual")
            if required is not None:
                write_line(f"  Required: {required}", size=8, gap=12)
            if actual is not None:
                write_line(f"  Actual: {actual}", size=8, gap=12)

            if item.get("reason"):
                write_line(f"  Reason: {item['reason']}", size=8, gap=12)

            sources = item.get("sources") or []
            for source in sources:
                if (
                    isinstance(source, dict)
                    and source.get("source_type") == "human_unavailable"
                ):
                    write_line(
                        "  Review note: Human reviewer declared this evidence unavailable.",
                        size=8,
                        gap=12,
                    )

    write_line(report["report_title"], size=16, gap=22, bold=True)
    write_line("PROCUREMENT SUMMARY", size=12, gap=18, bold=True)
    write_line(f"Total vendors evaluated: {report['total_vendors']}")
    write_line(f"Eligible vendors: {report['eligible_vendor_count']}")
    write_line(f"Excluded vendors: {report['excluded_vendor_count']}")
    write_line(f"Eligibility rule: {report['eligibility_rule']}")
    write_line(f"Ranking method: {report['ranking_method']}")

    write_line("")
    write_line("PROCUREMENT REQUIREMENTS", size=12, gap=18, bold=True)
    if report["requirements"]:
        for key, value in report["requirements"].items():
            write_line(f"{key}: {value}")
    else:
        write_line("No structured requirement summary was available.")

    write_line("")
    write_line("ELIGIBLE VENDORS - PRICE-BASED RANKING", size=12, gap=18, bold=True)

    if not report["eligible_vendors"]:
        write_line("No eligible vendor was found. No vendor passed all mandatory criteria.")
    else:
        for vendor in report["eligible_vendors"]:
            write_line(
                f"Rank {vendor['rank']}: {vendor['vendor_name']}",
                size=11,
                gap=16,
                bold=True,
            )
            write_line(f"Quoted price: {vendor.get('quotation_amount', 'Not available')}")
            write_line(f"Payment terms: {vendor.get('payment_terms') or 'Not available'}")
            write_line("Ranking basis: Lowest quoted price among eligible vendors.")
            write_criteria(vendor["criteria"])
            write_line("")

        top_vendor = report["eligible_vendors"][0]
        write_line("TOP PRICE-RANKED ELIGIBLE VENDOR", size=11, gap=16, bold=True)
        write_line(
            f"{top_vendor['vendor_name']} has the lowest available quotation "
            "among vendors that passed all evaluated criteria."
        )
        write_line(
            "This does not establish best overall value; review commercial "
            "terms and operational needs before selection."
        )

    write_line("")
    write_line("EXCLUDED VENDORS", size=12, gap=18, bold=True)

    if not report["excluded_vendors"]:
        write_line("No vendors were excluded.")
    else:
        for vendor in report["excluded_vendors"]:
            write_line(
                f"{vendor['vendor_name']} - {vendor['overall_status']}",
                size=10,
                gap=15,
                bold=True,
            )
            write_line(f"Quoted price: {vendor.get('quotation_amount', 'Not available')}")
            for reason in vendor["exclusion_reasons"]:
                write_line(
                    f"- {reason['classification']}: {reason['criterion']} "
                    f"({reason['status']})"
                )
                write_line(f"  {reason['reason']}", size=8, gap=12)
            write_line("Detailed criteria:")
            write_criteria(vendor["criteria"])
            write_line("")

    write_line("")
    write_line(report["decision_notice"], size=8, gap=12)

    data = document.tobytes()
    document.close()
    return data


# ---------- UI building blocks ----------

def render_stepper(states):
    """states: list of (name, hint, state) where state is
    done | active | locked | error."""
    parts = []
    for index, (name, hint, state) in enumerate(states, start=1):
        mark = {"done": "\u2713", "error": "!"}.get(state, str(index))
        parts.append(
            f'<div class="step {state}"><div class="dot">{mark}</div>'
            f'<div class="step-text"><div class="step-name">{esc(name)}</div>'
            f'<div class="step-hint">{esc(hint)}</div></div></div>'
        )
    st.markdown(
        f'<div class="stepper">{"".join(parts)}</div>',
        unsafe_allow_html=True,
    )


def status_card(kind, icon, title, description):
    st.markdown(
        f'<div class="status-card s-{kind}"><div class="icon">{icon}</div>'
        f'<div><div class="title">{esc(title)}</div>'
        f'<div class="desc">{esc(description)}</div></div></div>',
        unsafe_allow_html=True,
    )


def locked_card(message):
    st.markdown(f'<div class="locked">{esc(message)}</div>', unsafe_allow_html=True)


def metric_card(column, label, value, tone):
    with column:
        st.markdown(
            f'<div class="metric-card m-{tone}">'
            f'<div class="metric-label">{esc(label)}</div>'
            f'<div class="metric-value">{value}</div></div>',
            unsafe_allow_html=True,
        )


def criteria_dataframe(criteria):
    # Keep every displayed cell as text: Required/Actual can mix numbers
    # and strings, which Arrow serialization would otherwise reject.
    return pd.DataFrame([
        {
            "Criterion": str(item.get("criterion") or ""),
            "Required": "" if item.get("required") is None else str(item.get("required")),
            "Actual": "" if item.get("actual") is None else str(item.get("actual")),
            "Status": str(item.get("status") or "Unknown"),
            "Reason": str(item.get("reason") or ""),
        }
        for item in criteria
        if isinstance(item, dict)
    ])


# =====================================================
# DERIVED STATE (drives every enable/disable/open rule)
# =====================================================

status = get_status()
has_job = bool(st.session_state.thread_id)
is_busy = status in ("queued", "processing")
needs_review = status == "awaiting_review"
is_completed = status == "completed"
is_failed = status == "failed"

result = get_result()
vendors = get_vendors()
has_results = bool(vendors)


# =====================================================
# HEADER + PROGRESS STEPPER
# =====================================================

st.markdown(
    '<div class="brand-row"><div class="brand-mark">\u25c8</div>'
    '<div class="brand">Procure AI</div></div>'
    '<div class="subtitle">Evaluate vendor quotations and make better '
    "procurement decisions.</div>",
    unsafe_allow_html=True,
)

if not has_job:
    step_states = [
        ("Upload", "Add your PDFs", "active"),
        ("Analyse", "AI evaluation", "locked"),
        ("Review", "Fill gaps", "locked"),
        ("Report", "Download", "locked"),
    ]
elif is_failed:
    step_states = [
        ("Upload", "Submitted", "done"),
        ("Analyse", "Failed", "error"),
        ("Review", "Fill gaps", "locked"),
        ("Report", "Download", "locked"),
    ]
elif is_busy:
    step_states = [
        ("Upload", "Submitted", "done"),
        ("Analyse", "In progress\u2026", "active"),
        ("Review", "Fill gaps", "locked"),
        ("Report", "Download", "locked"),
    ]
elif needs_review:
    step_states = [
        ("Upload", "Submitted", "done"),
        ("Analyse", "Done", "done"),
        ("Review", "Your input needed", "active"),
        ("Report", "Preliminary", "locked"),
    ]
else:  # completed
    step_states = [
        ("Upload", "Submitted", "done"),
        ("Analyse", "Done", "done"),
        ("Review", "Resolved", "done"),
        ("Report", "Ready", "active"),
    ]

render_stepper(step_states)


# =====================================================
# 1. DOCUMENT UPLOAD
# Open by default for a new analysis; collapses once a job exists
# so the results move to the top of the screen.
# =====================================================

section_heading(
    "Upload your documents",
    "Add your procurement requirements and the vendor quotations.",
    number=1,
)

with st.expander("Documents", expanded=not has_job):

    col1, col2 = st.columns(2)

    with col1:
        requirement_file = st.file_uploader(
            "Procurement Requirements PDF",
            type=["pdf"],
            help="Upload the document describing what you need to purchase.",
            key="requirement_pdf",
            disabled=is_busy,
        )

    with col2:
        vendor_file = st.file_uploader(
            "Vendor Quotations PDF",
            type=["pdf"],
            help="Upload the document containing vendor quotations.",
            key="vendor_pdf",
            disabled=is_busy,
        )

    files_ready = requirement_file is not None and vendor_file is not None

    # Start is only available when both files exist AND nothing is running,
    # so users cannot launch duplicate analyses.
    start_clicked = st.button(
        "Start New Analysis" if has_job else "Start Analysis",
        type="primary",
        width="stretch",
        disabled=(not files_ready) or is_busy,
    )

    if is_busy:
        st.markdown(
            '<div class="hint">An analysis is running. You can start another '
            "one when it finishes.</div>",
            unsafe_allow_html=True,
        )
    elif not files_ready:
        missing = []
        if requirement_file is None:
            missing.append("requirements PDF")
        if vendor_file is None:
            missing.append("vendor quotations PDF")
        st.markdown(
            f'<div class="hint">Upload the {" and ".join(missing)} to enable '
            "this button.</div>",
            unsafe_allow_html=True,
        )

    if start_clicked:
        try:
            with st.spinner("Starting procurement analysis..."):
                response = start_analysis(requirement_file, vendor_file)

            st.session_state.thread_id = response["thread_id"]
            st.session_state.analysis_job = {
                "thread_id": response["thread_id"],
                "status": response.get("status", "queued"),
                "result": None,
            }
            st.rerun()

        except Exception as error:
            st.error(f"Could not start analysis: {error}")


# =====================================================
# CURRENT ANALYSIS STATUS
# =====================================================

if has_job:

    st.markdown("")
    status_col, refresh_col, reset_col = st.columns([6, 1.3, 1.3])

    with status_col:
        if is_busy:
            status_card(
                "neutral", "\u25cc", "Analysing your documents",
                "This page checks for updates automatically every few seconds.",
            )
        elif needs_review:
            status_card(
                "warn", "!", "Your input is needed",
                "Some vendor information is missing. Complete step 3 below.",
            )
        elif is_completed:
            status_card(
                "good", "\u2713", "Analysis complete",
                "Results and reports are ready.",
            )
        elif is_failed:
            status_card(
                "bad", "\u2715", "Analysis failed",
                "Check the backend logs, then start a new analysis.",
            )
        else:
            status_card("neutral", "i", f"Status: {status}", "")

    with refresh_col:
        # Only useful while something can still change.
        if st.button(
            "Refresh",
            width="stretch",
            disabled=not (is_busy or needs_review),
            help="Check for the latest results.",
        ):
            try:
                refresh_analysis()
                st.rerun()
            except Exception as error:
                st.error(f"Could not refresh: {error}")

    with reset_col:
        if st.button(
            "Clear",
            width="stretch",
            disabled=is_busy,
            help="Remove this analysis from the screen."
            if not is_busy
            else "Wait for the analysis to finish first.",
        ):
            reset_analysis()
            st.rerun()

    st.caption(f"Analysis ID: {st.session_state.thread_id}")

    # Auto-poll while queued / processing (needs Streamlit >= 1.37).
    if is_busy and hasattr(st, "fragment"):

        def _poll():
            before = get_status()
            try:
                refresh_analysis()
            except Exception:
                return
            if get_status() != before:
                st.rerun()

        st.fragment(run_every=3)(_poll)()


# =====================================================
# 2. VENDOR EVALUATION
# =====================================================

st.divider()

section_heading(
    "Vendor evaluation",
    "Compare compliance, commercial and risk findings across vendors.",
    number=2,
)

if has_results:

    eligible, excluded = classify_vendors(result)

    passed = sum(v.get("overall_status") == "Pass" for v in vendors)
    failed = sum(v.get("overall_status") == "Fail" for v in vendors)
    unknown = sum(v.get("overall_status") == "Unknown" for v in vendors)

    metrics = st.columns(4)
    metric_card(metrics[0], "Total vendors", len(vendors), "total")
    metric_card(metrics[1], "Pass", passed, "pass")
    metric_card(metrics[2], "Fail", failed, "fail")
    metric_card(metrics[3], "Unknown", unknown, "unknown")

    st.markdown("")

    # Headline answer first: who is the best price-ranked eligible vendor?
    if eligible:
        top = eligible[0]
        provisional = "" if is_completed else " (provisional)"
        st.markdown(
            f'<div class="hero"><div class="eyebrow">Top price-ranked eligible '
            f"vendor{provisional}</div>"
            f'<div class="name">{esc(vendor_name(top))}</div>'
            f'<div class="meta">Quoted price {esc(format_amount(top))} '
            f"\u00b7 passed every evaluated criterion \u00b7 lowest price among "
            f"{len(eligible)} eligible vendor{'s' if len(eligible) != 1 else ''}"
            f"</div></div>",
            unsafe_allow_html=True,
        )
    else:
        msg = (
            "No vendor has passed every criterion yet."
            if needs_review
            else "No vendor passed all mandatory criteria."
        )
        st.markdown(
            f'<div class="hero muted"><div class="eyebrow">No eligible vendor</div>'
            f'<div class="meta">{esc(msg)}</div></div>',
            unsafe_allow_html=True,
        )

    if not is_completed:
        st.caption(
            "Results are provisional until human review is completed. "
            "Vendors with unresolved criteria are shown as excluded for now."
        )

    tab_overview, tab_ranking, tab_excluded, tab_details = st.tabs([
        "Overview",
        f"Eligible ({len(eligible)})",
        f"Excluded ({len(excluded)})",
        "Details",
    ])

    with tab_overview:
        rows = []
        for vendor in vendors:
            compliance = vendor.get("compliance") or {}
            commercial = vendor.get("commercial") or {}
            risk = vendor.get("risk") or {}
            rows.append({
                "Vendor": vendor_name(vendor),
                "Compliance": compliance.get("status", "Unknown"),
                "Commercial": commercial.get("status", "Unknown"),
                "Risk": risk.get("overall_status", risk.get("status", "Unknown")),
                "Overall Result": vendor.get("overall_status", "Unknown"),
            })

        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True,
        )

    with tab_ranking:
        if not eligible:
            locked_card("No vendor is eligible yet.")
        else:
            st.caption("Ranked by lowest quoted price. This is not a quality score.")
            for rank, vendor in enumerate(eligible, start=1):
                terms = (vendor.get("commercial") or {}).get("payment_terms")
                st.markdown(
                    f'<div class="vendor-card {"first" if rank == 1 else ""}">'
                    f'<div class="rank">{rank}</div>'
                    f'<div class="vendor-main">'
                    f'<div class="vendor-name">{esc(vendor_name(vendor))}</div>'
                    f'<div class="vendor-sub">Payment terms: '
                    f'{esc(terms) if terms else "Not available"}</div></div>'
                    f'<div class="vendor-price"><div class="amt">'
                    f'{esc(format_amount(vendor))}</div>'
                    f'<div class="lbl">Quoted price</div></div></div>',
                    unsafe_allow_html=True,
                )

    with tab_excluded:
        if not excluded:
            locked_card("No vendors were excluded.")
        else:
            for vendor in excluded:
                # Vendors with unresolved evidence open first when review is pending.
                with st.expander(
                    f"{vendor_name(vendor)}  \u00b7  "
                    f"{vendor.get('overall_status', 'Unknown')}",
                    expanded=(needs_review and vendor.get("overall_status") == "Unknown"),
                ):
                    for reason in get_exclusion_reasons(vendor):
                        css = "r-fail" if reason["status"] == "Fail" else "r-unknown"
                        st.markdown(
                            f'<div class="reason {css}">'
                            f'<div class="tag">{esc(reason["classification"])}</div>'
                            f'<b>{esc(reason["criterion"])}</b> '
                            f'{status_badge(reason["status"])}<br>'
                            f'<span style="color:#91a0b5">{esc(reason["reason"])}</span>'
                            f"</div>",
                            unsafe_allow_html=True,
                        )

    with tab_details:
        st.caption("Full criteria for each vendor.")
        for vendor in vendors:
            with st.expander(
                f"{vendor_name(vendor)}  \u00b7  "
                f"{vendor.get('overall_status', 'Unknown')}"
            ):
                for section_name in ("compliance", "commercial", "risk"):
                    section = vendor.get(section_name) or {}
                    st.markdown(f"**{section_name.title()}**")

                    criteria = (
                        section.get("criteria")
                        or section.get("risk_criteria")
                        or []
                    )

                    if criteria:
                        st.dataframe(
                            criteria_dataframe(criteria),
                            width="stretch",
                            hide_index=True,
                        )
                    else:
                        st.caption("No detailed criteria available.")

                st.markdown("**AI Recommendation**")
                st.write(recommendation(vendor))

elif is_busy:
    locked_card("Results will appear here as soon as the analysis finishes.")

elif not is_failed:
    locked_card(
        "Vendor evaluation will appear here after you upload your documents "
        "and start the analysis."
    )


# =====================================================
# 3. HUMAN REVIEW
# Only "opens" (becomes interactive) when the backend asks for input.
# =====================================================

st.divider()

section_heading(
    "Human review",
    "Provide missing vendor information or mark it unavailable.",
    number=3,
)

review_request = result.get("review_request") or {}
requested_vendors = review_request.get("vendors") or []

if needs_review and requested_vendors:

    st.warning(
        "Only vendors without a confirmed failed requirement are shown. "
        "Entered values are human-provided evidence and are not independently verified."
    )

    instructions = review_request.get("instructions")
    if instructions:
        st.caption(instructions)

    # Numeric fields use number_input so values reach the backend as numbers.
    integer_fields = {"ram", "storage", "warranty_months", "delivery_days"}
    decimal_fields = {"quotation_amount"}

    evidence_by_vendor = {}
    invalid_inputs = []
    answerable_total = 0
    answered_total = 0

    for vendor_index, pending_vendor in enumerate(requested_vendors):
        name = vendor_name(pending_vendor)
        missing_fields = pending_vendor.get("missing_fields") or []

        with st.container(border=True):
            st.markdown(f"### {name}")

            if not missing_fields:
                st.caption("No missing fields were provided for this vendor.")

            for field_index, item in enumerate(missing_fields):
                criterion = item.get("criterion", "Missing criterion")
                evidence_field = item.get("evidence_field")
                is_last = field_index == len(missing_fields) - 1

                st.markdown(f"**{criterion}**")
                st.write(f"Required: {item.get('required', 'Not specified')}")
                current_value = item.get("current_value")
                st.write(
                    "Current value: "
                    + (str(current_value) if current_value is not None else "Unknown")
                )
                if item.get("reason"):
                    st.caption(item.get("reason"))

                if not isinstance(evidence_field, str) or not evidence_field.strip():
                    st.info(
                        "A structured manual field is not available for this criterion. "
                        "A revised quotation or official vendor document is required."
                    )
                    if not is_last:
                        st.divider()
                    continue

                answerable_total += 1

                action = st.selectbox(
                    "What would you like to do?",
                    options=[
                        "Choose an action",
                        "Provide information",
                        "Information unavailable",
                    ],
                    key=f"evidence_action_{vendor_index}_{field_index}",
                    help="Choose unavailable only when you cannot obtain supporting information.",
                )

                value = None
                if action == "Provide information":
                    input_key = f"evidence_value_{vendor_index}_{field_index}"

                    if evidence_field in integer_fields:
                        value = st.number_input(
                            f"{evidence_field.replace('_', ' ').title()} (whole number)",
                            min_value=0,
                            value=None,
                            step=1,
                            key=input_key,
                            placeholder="Enter a whole number, e.g. 24",
                        )
                    elif evidence_field in decimal_fields:
                        value = st.number_input(
                            "Quotation amount (numeric value)",
                            min_value=0.0,
                            value=None,
                            step=0.01,
                            format="%.2f",
                            key=input_key,
                            placeholder="Enter an amount, e.g. 62500.00",
                        )
                    else:
                        placeholders = {
                            "product_name": "e.g. Business Laptop",
                            "processor": "e.g. Intel Core i5-1335U",
                            "operating_system": "e.g. Windows 11 Pro",
                            "wifi": "e.g. Wi-Fi 6",
                            "manufacturer_support": "e.g. 1 year manufacturer support",
                        }
                        value = st.text_input(
                            f"{evidence_field.replace('_', ' ').title()}",
                            key=input_key,
                            placeholder=placeholders.get(
                                evidence_field,
                                "Enter the exact value from the vendor document",
                            ),
                        )

                elif action == "Information unavailable":
                    st.caption(
                        "This will mark the criterion as failed due to unavailable "
                        "evidence, based on your decision. The vendor will be excluded."
                    )

                if not is_last:
                    st.divider()

                if action == "Provide information":
                    if value is None or (isinstance(value, str) and not value.strip()):
                        invalid_inputs.append(f"{name}: {criterion} needs a value.")
                    else:
                        answered_total += 1
                        evidence_by_vendor.setdefault(
                            name, {"values": {}, "unavailable_fields": []}
                        )["values"][evidence_field] = (
                            value.strip() if isinstance(value, str) else value
                        )

                elif action == "Information unavailable":
                    answered_total += 1
                    evidence_by_vendor.setdefault(
                        name, {"values": {}, "unavailable_fields": []}
                    )["unavailable_fields"].append(evidence_field)

    # ---- Submit: enabled only when there is something valid to send ----
    if answerable_total:
        st.progress(
            answered_total / answerable_total,
            text=f"{answered_total} of {answerable_total} items answered",
        )

    can_submit = bool(evidence_by_vendor) and not invalid_inputs

    submit_clicked = st.button(
        "Submit Evidence and Reevaluate",
        type="primary",
        width="stretch",
        disabled=not can_submit,
    )

    if invalid_inputs:
        st.markdown(
            '<div class="hint">Complete the highlighted fields to continue:</div>',
            unsafe_allow_html=True,
        )
        for message in invalid_inputs:
            st.caption(f"\u2022 {message}")
    elif not evidence_by_vendor:
        st.markdown(
            '<div class="hint">Choose an action for at least one item to '
            "enable submission.</div>",
            unsafe_allow_html=True,
        )

    if submit_clicked and can_submit:
        evidence = [
            {
                "vendor_name": name,
                "values": payload["values"],
                "unavailable_fields": payload["unavailable_fields"],
            }
            for name, payload in evidence_by_vendor.items()
        ]

        try:
            with st.spinner("Reevaluating vendors using the submitted review..."):
                review_response = submit_review(
                    st.session_state.thread_id,
                    evidence,
                )
                st.session_state.analysis_job = get_analysis_status(
                    st.session_state.thread_id
                )

            if review_response.get("review_required"):
                st.info(
                    "Review submitted. Some criteria remain unresolved, "
                    "so another review may be required."
                )
            else:
                st.success("Review submitted and vendor reevaluation completed.")

            st.rerun()

        except Exception as error:
            st.error(f"Review submission failed: {error}")

elif is_completed:
    status_card(
        "good", "\u2713", "No further input needed",
        "Only vendors that pass all mandatory criteria are eligible. "
        "Final vendor selection remains a human decision.",
    )

elif is_busy:
    locked_card("Review fields will appear here if the analysis finds missing information.")

else:
    locked_card("No pending review. Fields appear here only when extra vendor evidence is required.")


# =====================================================
# 4. FINAL REPORT
# Downloads unlock as soon as results exist; labelled preliminary
# until human review is finished.
# =====================================================

st.divider()

section_heading(
    "Final report",
    "Download the procurement analysis for your records.",
    number=4,
)

if has_results:

    if not is_completed:
        st.caption(
            "Review is still pending, so these downloads are preliminary. "
            "Finish step 3 for the final report."
        )

    suffix = "" if is_completed else " (Preliminary)"
    col1, col2 = st.columns(2)

    with col1:
        try:
            pdf_bytes = build_pdf_report(result)
            pdf_error = None
        except Exception as error:
            pdf_bytes, pdf_error = b"", error

        st.download_button(
            f"Download PDF Report{suffix}",
            data=pdf_bytes,
            file_name="procure_ai_report.pdf",
            mime="application/pdf",
            width="stretch",
            type="primary" if is_completed else "secondary",
            disabled=pdf_error is not None,
        )
        if pdf_error is not None:
            st.caption(f"PDF could not be generated: {pdf_error}")

    with col2:
        st.download_button(
            f"Download JSON Report{suffix}",
            data=json.dumps(
                {
                    "procurement_report": build_report_data(result),
                    "analysis_result": result,
                },
                indent=2,
                ensure_ascii=False,
                default=str,
            ).encode("utf-8"),
            file_name="procure_ai_analysis.json",
            mime="application/json",
            width="stretch",
        )

else:
    # Render disabled buttons so users can see what will unlock.
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download PDF Report",
            data=b"",
            file_name="procure_ai_report.pdf",
            width="stretch",
            disabled=True,
            key="dl_pdf_locked",
        )
    with col2:
        st.download_button(
            "Download JSON Report",
            data=b"",
            file_name="procure_ai_analysis.json",
            width="stretch",
            disabled=True,
            key="dl_json_locked",
        )
    st.markdown(
        '<div class="hint">Reports unlock when the analysis produces results.</div>',
        unsafe_allow_html=True,
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.markdown(
    '<div style="text-align:center;color:#66768d;font-size:11px;padding:6px;'
    'letter-spacing:.08em;">PROCURE AI \u00b7 PROCUREMENT DECISION SUPPORT</div>',
    unsafe_allow_html=True,
)
