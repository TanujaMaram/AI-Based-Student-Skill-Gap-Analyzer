"""Custom CSS styles for a modern blue-and-white light theme dashboard."""

CUSTOM_CSS = """
<style>
    /* Page layout & typography */
    .stApp {
        background-color: #F8FAFC;
        color: #0F172A;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1220px;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #EFF6FF 100%);
        border-right: 1px solid #DBEAFE;
    }

    .sidebar-brand {
        background: linear-gradient(135deg, #1D4ED8 0%, #2563EB 100%);
        color: #FFFFFF;
        padding: 1.1rem 1rem;
        border-radius: 14px;
        margin-bottom: 1rem;
        box-shadow: 0 6px 18px rgba(29, 78, 216, 0.18);
    }

    .sidebar-brand h2 {
        margin: 0;
        font-size: 1.15rem;
        font-weight: 700;
        color: #FFFFFF;
        line-height: 1.3;
    }

    .sidebar-brand p {
        margin: 0.35rem 0 0 0;
        font-size: 0.8rem;
        color: #DBEAFE;
    }

    .sidebar-status-card {
        background-color: #FFFFFF;
        border: 1px solid #BFDBFE;
        border-radius: 12px;
        padding: 0.9rem;
        margin-top: 0.75rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }

    .sidebar-status-title {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #1D4ED8;
        font-weight: 700;
        margin-bottom: 0.35rem;
    }

    /* Hero banner */
    .hero-banner {
        background: linear-gradient(135deg, #1E3A8A 0%, #1D4ED8 55%, #2563EB 100%);
        color: #FFFFFF;
        padding: 1.5rem 1.75rem;
        border-radius: 16px;
        margin-bottom: 1.25rem;
        box-shadow: 0 10px 25px rgba(29, 78, 216, 0.16);
    }

    .hero-banner h1 {
        margin: 0;
        font-size: 1.75rem;
        font-weight: 800;
        color: #FFFFFF;
        letter-spacing: -0.02em;
    }

    .hero-banner p {
        margin: 0.45rem 0 0 0;
        font-size: 0.96rem;
        color: #DBEAFE;
        line-height: 1.5;
    }

    /* Metric KPI cards */
    .kpi-card {
        background-color: #FFFFFF;
        border: 1px solid #DBEAFE;
        border-top: 4px solid #1D4ED8;
        border-radius: 14px;
        padding: 1rem 1.1rem;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
        height: 100%;
    }

    .kpi-label {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }

    .kpi-value {
        font-size: 1.85rem;
        font-weight: 800;
        color: #1D4ED8;
        line-height: 1.15;
    }

    .kpi-sub {
        font-size: 0.82rem;
        color: #475569;
        margin-top: 0.35rem;
    }

    /* Section cards */
    .white-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.2rem 1.3rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }

    .card-header-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.75rem;
        display: flex;
        align-items: center;
        gap: 0.45rem;
    }

    /* Skill pill badges */
    .pill-container {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.4rem;
    }

    .skill-pill-matched {
        background-color: #EFF6FF;
        color: #1E40AF;
        border: 1px solid #93C5FD;
        border-radius: 999px;
        padding: 0.32rem 0.75rem;
        font-size: 0.83rem;
        font-weight: 600;
        display: inline-block;
    }

    .skill-pill-missing-essential {
        background-color: #FEF2F2;
        color: #991B1B;
        border: 1px solid #FECACA;
        border-radius: 999px;
        padding: 0.32rem 0.75rem;
        font-size: 0.83rem;
        font-weight: 600;
        display: inline-block;
    }

    .skill-pill-missing-important {
        background-color: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
        border-radius: 999px;
        padding: 0.32rem 0.75rem;
        font-size: 0.83rem;
        font-weight: 600;
        display: inline-block;
    }

    .skill-pill-missing-recommended {
        background-color: #F1F5F9;
        color: #334155;
        border: 1px solid #CBD5E1;
        border-radius: 999px;
        padding: 0.32rem 0.75rem;
        font-size: 0.83rem;
        font-weight: 600;
        display: inline-block;
    }

    /* Learning resource card */
    .resource-card {
        background-color: #FFFFFF;
        border: 1px solid #DBEAFE;
        border-left: 5px solid #1D4ED8;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.85rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }

    .resource-title {
        font-size: 1rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0.25rem 0;
    }

    .resource-meta {
        font-size: 0.83rem;
        color: #475569;
        margin-bottom: 0.55rem;
    }

    .priority-badge {
        display: inline-block;
        padding: 0.16rem 0.55rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }

    .badge-essential {
        background-color: #DBEAFE;
        color: #1E3A8A;
    }

    .badge-important {
        background-color: #E0F2FE;
        color: #0369A1;
    }

    .badge-recommended {
        background-color: #F1F5F9;
        color: #475569;
    }

    .resource-link-btn {
        display: inline-block;
        background-color: #1D4ED8;
        color: #FFFFFF !important;
        text-decoration: none;
        padding: 0.38rem 0.85rem;
        border-radius: 8px;
        font-size: 0.82rem;
        font-weight: 600;
    }

    .resource-link-btn:hover {
        background-color: #1E40AF;
    }

    /* Primary buttons */
    div.stButton > button[kind="primary"] {
        background-color: #1D4ED8;
        border-color: #1D4ED8;
        color: #FFFFFF;
        font-weight: 600;
        border-radius: 10px;
    }

    div.stButton > button[kind="primary"]:hover {
        background-color: #1E40AF;
        border-color: #1E40AF;
    }

    div.stDownloadButton > button {
        background-color: #1D4ED8;
        border-color: #1D4ED8;
        color: #FFFFFF;
        font-weight: 600;
        border-radius: 10px;
    }

    div.stDownloadButton > button:hover {
        background-color: #1E40AF;
        border-color: #1E40AF;
    }
</style>
"""
