import hashlib
import html
import calendar
import json
import re
import time
import unicodedata
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from io import BytesIO
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
import extra_streamlit_components as stx
import plotly.express as px

st.set_page_config(page_title="Aile Bütçe Takip", page_icon="💠", layout="wide", initial_sidebar_state="expanded")

# Bu cihazda oturumu açık tutmak için tarayıcı çerezi (şifre saklanmaz).
_cookie_manager = stx.CookieManager(key="aile_butce_auth_cookie")

# ---------- Calm graphite finance theme ----------
st.markdown(r"""
<style>
:root{
  --bg:#0c0f14;
  --surface:#131820;
  --surface-2:#1a212c;
  --line:rgba(255,255,255,.08);
  --line-strong:rgba(255,255,255,.14);
  --text:#f1f5f9;
  --text-secondary:#cbd5e1;
  --muted:#94a3b8;
  --accent:#34d399;
  --amber:#f59e0b;
  --danger:#f87171;
}
.block-container{max-width:1360px;padding-top:1.25rem;padding-bottom:2.5rem}
[data-testid="stAppViewContainer"]{background:var(--bg)}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#0f131a;border-right:1px solid var(--line)}
[data-testid="stSidebar"] .block-container{padding-top:1.25rem}
[data-testid="stSidebar"] hr{border-color:var(--line);margin:1rem 0}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li,[data-testid="stCaptionContainer"]{color:var(--text)}
[data-testid="stCaptionContainer"]{color:var(--muted)!important}
label,[data-testid="stWidgetLabel"] p,[data-testid="stWidgetLabel"] label,[data-testid="stRadio"] label,[data-testid="stCheckbox"] label{color:var(--text-secondary)!important;font-size:.875rem}
[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stDateInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stMultiSelect"] [data-baseweb="select"]>div{
  color:var(--text)!important;-webkit-text-fill-color:var(--text)!important;
  background:var(--surface-2)!important;border-color:var(--line-strong)!important;border-radius:10px!important
}
[data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"]{background:var(--surface-2)!important;color:var(--text)!important;border:1px solid var(--line-strong)!important}
[role="option"],[role="option"] *{color:var(--text)!important}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"] button{
  border-radius:10px;font-weight:500;min-height:2.4rem;
  transition:background-color .15s ease,border-color .15s ease,color .15s ease
}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible,[data-testid="stFormSubmitButton"] button:focus-visible{
  outline:2px solid var(--accent);outline-offset:2px
}
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"] button[kind="primary"],button[data-testid="stBaseButton-primary"]{
  background:#e2e8f0!important;border:1px solid #e2e8f0!important;color:#0c0f14!important;-webkit-text-fill-color:#0c0f14!important
}
.stButton>button[kind="primary"]:hover,button[data-testid="stBaseButton-primary"]:hover{
  background:#ffffff!important;border-color:#ffffff!important
}
.stButton>button:not([kind="primary"]),.stDownloadButton>button{
  background:var(--surface-2);border:1px solid var(--line-strong);color:var(--text)
}
.stButton>button:not([kind="primary"]):hover,.stDownloadButton>button:hover{
  background:#222b39;border-color:rgba(255,255,255,.24);color:#ffffff
}
[data-testid="stForm"]{border:1px solid var(--line);border-radius:12px;padding:1.25rem;background:var(--surface)}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:12px;overflow:hidden}
[data-testid="stExpander"]{border:1px solid var(--line);border-radius:12px;background:var(--surface);overflow:hidden}
[data-testid="stExpander"] summary,[data-testid="stExpander"] summary p{color:var(--text)!important;font-weight:500}
[data-testid="stAlert"]{border-radius:10px}
[data-testid="stVerticalBlockBorderWrapper"]{border-color:var(--line)!important;border-radius:12px!important;background:var(--surface)}
.page-header{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px;padding:4px 0 16px;border-bottom:1px solid var(--line);margin-bottom:16px}
.page-title{margin:0;font-size:clamp(1.4rem,2vw,1.75rem);font-weight:600;line-height:1.2;letter-spacing:-.025em;color:var(--text)}
.page-sub{margin:4px 0 0;font-size:.875rem;color:var(--muted)}
.status-badge{display:inline-flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;font-size:.78rem;font-weight:500;border:1px solid var(--line-strong);background:var(--surface);color:var(--text-secondary)}
.status-dot{width:7px;height:7px;border-radius:50%;display:inline-block;flex-shrink:0}
.cycle-card{background:var(--surface);border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:12px;padding:14px 16px;margin-bottom:16px}
.cycle-card--pause{border-left-color:var(--amber)}
.cycle-top{font-size:.875rem;color:var(--text);line-height:1.45}
.cycle-meta{color:var(--muted);font-size:.82rem}
.cycle-live{display:flex;align-items:flex-start;gap:8px;font-size:.85rem;line-height:1.45;color:var(--text-secondary)}
.cycle-live .status-dot{margin-top:6px}
.kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin-bottom:20px}
.kpi-card{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:6px}
.kpi-label{font-size:.8rem;font-weight:500;color:var(--muted)}
.kpi-value{font-size:1.45rem;font-weight:600;color:var(--text);font-variant-numeric:tabular-nums;letter-spacing:-.02em;white-space:nowrap}
.kpi-value--pos{color:var(--accent)}
.kpi-value--neg{color:var(--danger)}
.kpi-meta{font-size:.75rem;color:var(--muted);font-variant-numeric:tabular-nums}
.plan-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-bottom:16px}
.plan-card{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:16px}
.plan-card-head{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid var(--line)}
.plan-card-title{font-size:.9rem;font-weight:600;color:var(--text)}
.plan-card-total{font-size:.9rem;font-weight:600;color:var(--text);font-variant-numeric:tabular-nums}
.plan-row{margin-bottom:10px}
.plan-row:last-child{margin-bottom:0}
.plan-row-top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-size:.84rem;margin-bottom:4px}
.plan-row-name{color:var(--text-secondary)}
.plan-row-val{color:var(--text);font-weight:500;font-variant-numeric:tabular-nums;white-space:nowrap}
.plan-bar-track{height:4px;background:rgba(255,255,255,.06);border-radius:999px;overflow:hidden}
.plan-bar-fill{height:100%;border-radius:999px}
.section-head{margin:20px 0 10px}
.section-title{font-weight:600;font-size:1rem;letter-spacing:-.015em;color:var(--text)}
.section-sub,.small-muted,.kpi-note{font-size:.82rem;color:var(--muted)!important;margin-top:2px}
.sidebar-brand{font-size:1.15rem;font-weight:600;color:var(--text);letter-spacing:-.02em;margin:0}
.sidebar-sub{font-size:.78rem;color:var(--muted);margin-top:4px}
hr{border-color:var(--line)}
@media(max-width:800px){.block-container{padding-top:.75rem;padding-left:1rem;padding-right:1rem}.kpi-value{font-size:1.3rem}}
</style>
""", unsafe_allow_html=True)

CATEGORIES = [
    "Market", "Faturalar", "Ulaşım", "Ulaşım / Seyahat", "Restoran / Yemek",
    "Giyim", "Çocuk", "Sağlık", "Ev / Yaşam", "Eğitim / Kırtasiye",
    "Online alışveriş", "Dijital abonelik", "Dijital abonelik / Oyun", "Kişisel bakım",
    "Bankacılık ücreti", "Resmi ödeme", "Kişisel alışveriş", "Taksit", "İade", "Kontrol edilecek",
    "Toplam harcama", "Kart toplamı", "Diğer"
]
OWNERS = ["Ben", "Eşim", "Ortak", "Diğer", "Belirsiz"]
COLLECTIONS = {"monthly_budgets", "transactions", "cards", "statements", "app_meta"}
# Comma-decimal amounts must be matched before integers; OCR can also lose the decimal point (1,34144 -> 1,341.44).
AMOUNT_TOKEN_RE = r"(?<![A-Za-z0-9/])(?:\d{1,3},\d{3}\d{2}|\d{1,3}(?:,\d{3})+(?:\.\d{2})?|\d+,\d{2}|\d+(?:\.\d{2})?)(?:\(-\))?"

# ---------- Secrets / Firebase Auth ----------
def get_secret_section(key):
    try:
        return st.secrets[key]
    except Exception:
        return {}

FB = get_secret_section("firebase")
AI = get_secret_section("openai")
PROJECT_ID = str(FB.get("project_id", "")).strip()
API_KEY = str(FB.get("api_key", "")).strip()
FS_ROOT = f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}/databases/(default)/documents" if PROJECT_ID else ""
FS_DOC_ROOT = f"projects/{PROJECT_ID}/databases/(default)/documents" if PROJECT_ID else ""


def money(value):
    try:
        amount = float(value)
        # Whole-lira amounts stay compact (54.000 TL); preserve kuruş when present.
        formatted = f"{amount:,.0f}" if amount.is_integer() else f"{amount:,.2f}"
        return f"{formatted} TL".replace(",", "X").replace(".", ",").replace("X", ".")
    except (ValueError, TypeError):
        return "0 TL"


AYLAR_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

def today_tr():
    return datetime.now(ZoneInfo("Europe/Istanbul")).date()

def month_label_tr(month_key):
    try:
        year, month = map(int, str(month_key)[:7].split("-"))
        return f"{AYLAR_TR[month - 1]} {year}"
    except Exception:
        return str(month_key)

def add_months(year, month, delta=1):
    n = year * 12 + (month - 1) + delta
    return n // 12, n % 12 + 1

def scheduled_statement_dates(month_key, cutoff_day, due_day):
    year, month = map(int, month_key.split("-"))
    cutoff = date(year, month, min(int(cutoff_day), calendar.monthrange(year, month)[1]))
    due_year, due_month = add_months(year, month, 1)
    due = date(due_year, due_month, min(int(due_day), calendar.monthrange(due_year, due_month)[1]))
    return cutoff, due

def payment_cycle_dates(month_key):
    year, month = map(int, month_key.split("-"))
    prev_year, prev_month = add_months(year, month, -1)
    wife_cutoff = date(prev_year, prev_month, min(30, calendar.monthrange(prev_year, prev_month)[1]))
    my_cutoff = date(year, month, 7)
    salary_payday = date(year, month, 15)
    return wife_cutoff, my_cutoff, salary_payday

def spending_cycle_window(month_key):
    """Return (cycle_start, cycle_end) for the spending period of `month_key`.

    `cycle_end` is the final day of the statement before rolling into the next
    month (30th of the preceding month, or last day of February).
    """
    year, month = map(int, str(month_key)[:7].split("-"))
    prev_year, prev_month = add_months(year, month, -1)
    prev2_year, prev2_month = add_months(year, month, -2)
    prev_wife_cutoff = date(prev2_year, prev2_month, min(30, calendar.monthrange(prev2_year, prev2_month)[1]))
    cycle_start = prev_wife_cutoff + timedelta(days=1)
    cycle_end = date(prev_year, prev_month, min(30, calendar.monthrange(prev_year, prev_month)[1]))
    return cycle_start, cycle_end

def daily_spending_summary(month_key, net_cash, total_income, today=None):
    """Compute daily spending allowance based on the statement's last day."""
    today = today or today_tr()
    cycle_start, cycle_end = spending_cycle_window(month_key)
    total_days = (cycle_end - cycle_start).days + 1
    end_label = f"{cycle_end.day} {AYLAR_TR[cycle_end.month - 1]}"

    if today > cycle_end:
        return {
            "display_value": "—",
            "meta": f"{end_label} son gün geçti",
            "css_class": "kpi-value",
            "daily_amount": None,
            "remaining_days": 0,
            "total_days": total_days,
            "cycle_start": cycle_start,
            "cycle_end": cycle_end,
            "status": "ended",
        }

    if today < cycle_start:
        days_count = total_days
        day_meta = f"{end_label} son gün · {total_days} günlük dönem"
        status = "future"
    else:
        days_count = (cycle_end - today).days + 1
        day_meta = f"{end_label} son gün · {days_count} gün kaldı"
        status = "active"

    if total_income <= 0 and net_cash == 0:
        return {
            "display_value": money(0),
            "meta": f"Gelir bekleniyor · {end_label} son gün",
            "css_class": "kpi-value",
            "daily_amount": 0.0,
            "remaining_days": days_count,
            "total_days": total_days,
            "cycle_start": cycle_start,
            "cycle_end": cycle_end,
            "status": status,
        }

    if net_cash < 0:
        return {
            "display_value": money(0),
            "meta": f"Bütçe açığı · {day_meta}",
            "css_class": "kpi-value kpi-value--neg",
            "daily_amount": 0.0,
            "remaining_days": days_count,
            "total_days": total_days,
            "cycle_start": cycle_start,
            "cycle_end": cycle_end,
            "status": status,
        }

    daily_amount = net_cash / days_count
    return {
        "display_value": money(round(daily_amount)),
        "meta": day_meta,
        "css_class": "kpi-value kpi-value--pos" if daily_amount > 0 else "kpi-value",
        "daily_amount": daily_amount,
        "remaining_days": days_count,
        "total_days": total_days,
        "cycle_start": cycle_start,
        "cycle_end": cycle_end,
        "status": status,
    }

def resolve_daily_spending(uid, selected_month, net_cash, total_income, today=None):
    """Return daily spending summary for `selected_month`, falling back to the
    live active salary period when `selected_month`'s spending window has ended.
    """
    today = today or today_tr()
    info = daily_spending_summary(selected_month, net_cash, total_income, today=today)
    if info["status"] != "ended":
        return info

    active_month_key, _, _ = active_spending_status(today)
    if active_month_key == selected_month:
        return info

    try:
        active_budget = get_budget(uid, active_month_key) or default_budget(active_month_key)
    except Exception:
        active_budget = default_budget(active_month_key)
    active_removed = set(str(x) for x in (active_budget.get("removedExpenses", []) or []))
    active_income = active_budget.get("income", {}) or {}
    active_expenses = {
        str(k): v for k, v in (active_budget.get("expenses", {}) or {}).items()
        if str(k) not in active_removed
    }
    active_total_income = sum(float(v or 0) for v in active_income.values())
    active_total_expenses = sum(float(v or 0) for v in active_expenses.values())
    active_net_cash = active_total_income - active_total_expenses

    live_info = daily_spending_summary(active_month_key, active_net_cash, active_total_income, today=today)
    live_info["meta"] = f"{month_label_tr(active_month_key)} · {live_info['meta']}"
    return live_info

def format_date_range_tr(start_date, end_date):
    """Format a Turkish date range compactly when both dates share a month."""
    if start_date.month == end_date.month:
        return f"{start_date.day}–{end_date.day} {AYLAR_TR[end_date.month - 1]}"
    return f"{start_date.day} {AYLAR_TR[start_date.month - 1]}–{end_date.day} {AYLAR_TR[end_date.month - 1]}"

def active_spending_status(today):
    """Return the active salary month key, live status text, and pause flag for today."""
    wife_cutoff = date(today.year, today.month, min(30, calendar.monthrange(today.year, today.month)[1]))
    my_cutoff = date(today.year, today.month, 7)
    next_year, next_month = add_months(today.year, today.month, 1)
    next2_year, next2_month = add_months(today.year, today.month, 2)
    today_month_name = AYLAR_TR[today.month - 1]
    if today <= my_cutoff:
        salary_month_key = f"{next_year}-{next_month:02d}"
        salary_month_name = AYLAR_TR[next_month - 1]
        is_pause = True
        text = (
            f"<strong>Şu an ({today.day} {today_month_name}):</strong> "
            f"Eşinin kartından <strong>15 {salary_month_name}</strong> maaşını harcıyorsun · "
            f"<strong>{my_cutoff.day} {today_month_name}</strong> kesimine kadar kendi kartına dokunma"
        )
    elif today <= wife_cutoff:
        salary_month_key = f"{next_year}-{next_month:02d}"
        salary_month_name = AYLAR_TR[next_month - 1]
        next_salary_month_name = AYLAR_TR[next2_month - 1]
        is_pause = False
        text = (
            f"<strong>Şu an ({today.day} {today_month_name}):</strong> "
            f"Kendi kartından <strong>15 {salary_month_name}</strong> maaşını harcıyorsun · "
            f"{wife_cutoff.day} {today_month_name} sonrası <strong>15 {next_salary_month_name}</strong> maaşına geçilecek"
        )
    else:
        salary_month_key = f"{next2_year}-{next2_month:02d}"
        salary_month_name = AYLAR_TR[next2_month - 1]
        next_cutoff_month_name = AYLAR_TR[next_month - 1]
        is_pause = True
        text = (
            f"<strong>Şu an ({today.day} {today_month_name}):</strong> "
            f"Eşinin kartından <strong>15 {salary_month_name}</strong> maaşını harcıyorsun · "
            f"<strong>7 {next_cutoff_month_name}</strong> kesimine kadar kendi kartına dokunma"
        )
    return salary_month_key, text, is_pause

def render_payment_cycle_banner(month_key):
    salary_month_key, status_text, is_pause = active_spending_status(today_tr())
    if salary_month_key != month_key:
        status_text += f" · Güncel harcama dönemi: <strong>{month_label_tr(salary_month_key)}</strong>"
    card_cls = "cycle-card cycle-card--pause" if is_pause else "cycle-card"
    dot_color = "var(--amber)" if is_pause else "var(--accent)"
    st.markdown(
        f'<div class="{card_cls}">'
        f'<div class="cycle-live"><span class="status-dot" style="background:{dot_color}"></span><div>{status_text}</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )

def section(icon, title, subtitle=""):
    sub_html = f'<div class="section-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="section-head"><div class="section-title">{html.escape(title)}</div>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def title_hero(month_label, subtitle="Aile gelirleri, ödemeler ve kart harcamaları tek yerde.", closed=False):
    dot_color = "var(--amber)" if closed else "var(--accent)"
    badge_text = "Kapalı dönem" if closed else "Açık dönem"
    st.markdown(
        '<div class="page-header">'
        f'<div><h1 class="page-title">{html.escape(month_label)}</h1><p class="page-sub">{html.escape(subtitle)}</p></div>'
        f'<span class="status-badge"><span class="status-dot" style="background:{dot_color}"></span>{badge_text}</span>'
        "</div>",
        unsafe_allow_html=True,
    )


def to_fs_value(value):
    if value is None:
        return {"nullValue": None}
    if isinstance(value, bool):
        return {"booleanValue": value}
    if isinstance(value, int):
        return {"integerValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    if isinstance(value, (list, tuple)):
        return {"arrayValue": {"values": [to_fs_value(x) for x in value]}}
    if isinstance(value, dict):
        return {"mapValue": {"fields": {str(k): to_fs_value(v) for k, v in value.items()}}}
    return {"stringValue": str(value)}


def from_fs_value(value):
    if "stringValue" in value:
        return value["stringValue"]
    if "integerValue" in value:
        return int(value["integerValue"])
    if "doubleValue" in value:
        return float(value["doubleValue"])
    if "booleanValue" in value:
        return bool(value["booleanValue"])
    if "nullValue" in value:
        return None
    if "timestampValue" in value:
        return value["timestampValue"]
    if "mapValue" in value:
        return from_fs_fields(value["mapValue"].get("fields", {}))
    if "arrayValue" in value:
        return [from_fs_value(x) for x in value["arrayValue"].get("values", [])]
    return None


def from_fs_fields(fields):
    return {key: from_fs_value(value) for key, value in fields.items()}


def to_fs_fields(data):
    return {key: to_fs_value(value) for key, value in data.items()}


def auth_url(path):
    return f"https://identitytoolkit.googleapis.com/v1/{path}?key={API_KEY}"


def login(email, password, remember_device=False):
    response = requests.post(
        auth_url("accounts:signInWithPassword"),
        json={"email": email, "password": password, "returnSecureToken": True},
        timeout=20,
    )
    if response.status_code != 200:
        try:
            message = response.json().get("error", {}).get("message", "Giriş başarısız.")
        except Exception:
            message = "Giriş başarısız."
        raise ValueError(message.replace("_", " "))
    data = response.json()
    st.session_state["auth"] = {
        "id_token": data["idToken"], "refresh_token": data["refreshToken"],
        "uid": data["localId"], "email": data.get("email", email),
        "expires_at": time.time() + int(data.get("expiresIn", 3600)) - 60,
        "remember_device": bool(remember_device),
    }
    if remember_device:
        _cookie_manager.set(
            "fb_session",
            json.dumps({"refresh_token": data["refreshToken"], "email": data.get("email", email)}),
            key="set_login_session",
            expires_at=datetime.now() + timedelta(days=365),
            same_site="lax",
            secure=True,
        )
    else:
        try:
            _cookie_manager.delete("fb_session", key="delete_login_session")
        except Exception:
            pass


def restore_auth_from_cookie():
    """Restore a trusted-device session without asking for the password again."""
    if st.session_state.get("auth"):
        return True
    try:
        cookies = _cookie_manager.get_all(key="read_saved_session_cookie") or {}
        raw_session = cookies.get("fb_session")
        if not raw_session:
            return False
        saved = json.loads(raw_session)
        refresh_token = saved.get("refresh_token", "")
        email = saved.get("email", "")
        if not refresh_token:
            return False
        response = requests.post(
            f"https://securetoken.googleapis.com/v1/token?key={API_KEY}",
            data={"grant_type": "refresh_token", "refresh_token": refresh_token},
            timeout=20,
        )
        if response.status_code != 200:
            try:
                _cookie_manager.delete("fb_session", key="delete_expired_session")
            except Exception:
                pass
            return False
        data = response.json()
        new_refresh_token = data.get("refresh_token", refresh_token)
        st.session_state["auth"] = {
            "id_token": data["id_token"],
            "refresh_token": new_refresh_token,
            "uid": data.get("user_id", ""),
            "email": email,
            "expires_at": time.time() + int(data.get("expires_in", 3600)) - 60,
            "remember_device": True,
        }
        _cookie_manager.set(
            "fb_session",
            json.dumps({"refresh_token": new_refresh_token, "email": email}),
            key="set_restored_session",
            expires_at=datetime.now() + timedelta(days=365),
            same_site="lax",
            secure=True,
        )
        return bool(st.session_state["auth"]["uid"])
    except Exception:
        return False

def current_auth():
    return st.session_state.get("auth")


def logout():
    get_budget.clear()
    load_transactions.clear()
    for key in ["auth", "import_preview", "import_source_name", "quick_card_preference_loaded", "quick_card_preference"]:
        st.session_state.pop(key, None)
    try:
        _cookie_manager.delete("fb_session", key="delete_logout_session")
    except Exception:
        pass
    st.rerun()


def get_id_token():
    auth = current_auth()
    # Public mode: no Firebase Authentication token is used.
    if not auth or auth.get("public_mode"):
        return None
    if time.time() < auth["expires_at"]:
        return auth["id_token"]
    response = requests.post(
        f"https://securetoken.googleapis.com/v1/token?key={API_KEY}",
        data={"grant_type": "refresh_token", "refresh_token": auth["refresh_token"]}, timeout=20,
    )
    if response.status_code != 200:
        st.session_state.pop("auth", None)
        raise RuntimeError("Oturum süresi doldu. Yeniden giriş yapın.")
    data = response.json()
    auth.update({
        "id_token": data["id_token"], "refresh_token": data.get("refresh_token", auth["refresh_token"]),
        "uid": data.get("user_id", auth["uid"]), "expires_at": time.time() + int(data.get("expires_in", 3600)) - 60,
    })
    st.session_state["auth"] = auth
    if auth.get("remember_device"):
        try:
            _cookie_manager.set(
                "fb_session",
                json.dumps({"refresh_token": auth["refresh_token"], "email": auth.get("email", "")}),
                key="set_refreshed_session",
                expires_at=datetime.now() + timedelta(days=365),
                same_site="lax",
                secure=True,
            )
        except Exception:
            pass
    return auth["id_token"]


def fs_request(method, url, **kwargs):
    headers = kwargs.pop("headers", {})
    token = get_id_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    else:
        headers.pop("Authorization", None)
    headers["Content-Type"] = "application/json"
    response = requests.request(method, url, headers=headers, timeout=30, **kwargs)
    if response.status_code == 401:
        st.session_state.pop("auth", None)
        raise RuntimeError("Firebase oturumu geçersiz. Yeniden giriş yapın.")
    if response.status_code >= 400:
        try:
            detail = response.json().get("error", {}).get("message", response.text)
        except Exception:
            detail = response.text
        raise RuntimeError(f"Firestore isteği başarısız ({response.status_code}): {detail}")
    if response.status_code == 204 or not response.text:
        return None
    return response.json()


@st.cache_data(ttl=60, show_spinner=False)
def get_document(collection, doc_id):
    if collection not in COLLECTIONS:
        raise ValueError("İzin verilmeyen koleksiyon.")
    url = f"{FS_ROOT}/{collection}/{doc_id}"
    token = get_id_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = requests.get(url, headers=headers, timeout=20)

    # With Firestore REST + ownerUid-scoped rules, GET on a document that does
    # not exist can surface as 403 instead of 404. app_meta is queried by ownerUid
    # as a safe fallback, so missing month-close/preference docs are treated as absent.
    if response.status_code == 403 and collection in {"app_meta", "monthly_budgets"}:
        # A missing document may be reported as 403 by owner-scoped Firestore rules.
        # Fall back to a collection query so a not-yet-created month can use defaults.
        auth = current_auth() or {}
        uid = auth.get("uid")
        if uid:
            try:
                owned_docs = list_documents(collection, uid, limit=1000)
                return next((row for row in owned_docs if str(row.get("id", "")) == str(doc_id)), None)
            except Exception as exc:
                raise RuntimeError(
                    f"Firestore {collection} koleksiyonu için erişim reddedildi. "
                    "Firebase Console → Firestore Database → Rules bölümünde güncel güvenlik kurallarını yayımlayın. "
                    f"Ayrıntı: {exc}"
                ) from exc

    if response.status_code == 404:
        return None
    if response.status_code >= 400:
        try:
            detail = response.json().get("error", {}).get("message", response.text)
        except Exception:
            detail = response.text
        raise RuntimeError(f"Firestore belge okuma hatası ({response.status_code}): {detail}")
    doc = response.json()
    item = from_fs_fields(doc.get("fields", {}))
    item["id"] = doc["name"].rsplit("/", 1)[-1]
    return item

def clear_firestore_caches():
    """Clear cached Firestore reads after writes so updated values appear immediately."""
    for cache_name in ("get_document", "list_documents", "get_budget", "load_transactions",
                       "load_collection", "get_month_closure", "get_active_month_preference"):
        cached = globals().get(cache_name)
        if cached is not None and hasattr(cached, "clear"):
            cached.clear()


def write_document(collection, doc_id, data):
    if collection not in COLLECTIONS:
        raise ValueError("İzin verilmeyen koleksiyon.")
    data = dict(data)
    params = [("updateMask.fieldPaths", key) for key in data.keys()]
    url = f"{FS_ROOT}/{collection}/{doc_id}"
    result = fs_request("PATCH", url, params=params, json={"fields": to_fs_fields(data)})
    clear_firestore_caches()
    return result


def create_document(collection, data, doc_id=None):
    if collection not in COLLECTIONS:
        raise ValueError("İzin verilmeyen koleksiyon.")
    url = f"{FS_ROOT}/{collection}"
    params = {"documentId": doc_id} if doc_id else None
    result = fs_request("POST", url, params=params, json={"fields": to_fs_fields(data)})
    clear_firestore_caches()
    return result


def month_closure_doc_id(uid, month_key):
    return f"{uid}_month_closure_{month_key}"


@st.cache_data(ttl=60, show_spinner=False)
def get_month_closure(uid, month_key):
    """Read the selected month's close state from the user's own app_meta document."""
    return get_document("app_meta", month_closure_doc_id(uid, month_key)) or {}


def set_month_closure(uid, month_key, closed, rows=None):
    """Close/reopen a month and save a small snapshot for auditability."""
    doc_id = month_closure_doc_id(uid, month_key)
    existing = get_document("app_meta", doc_id)
    now_iso = datetime.utcnow().isoformat(timespec="seconds")
    payload = {
        "ownerUid": uid,
        "key": f"month_closure_{month_key}",
        "month": month_key,
        "closed": bool(closed),
        "status": "Kapalı" if closed else "Açık",
        "updatedAt": now_iso,
    }
    if closed:
        if rows is None:
            rows = load_transactions(uid, month_key)
        ignored_types = {"payment", "card_payment", "kart ödemesi", "quick_total", "quick_expense"}
        eligible = [r for r in rows if str(r.get("transactionType", "")).strip().lower() not in ignored_types]
        payload["closedAt"] = now_iso
        payload["transactionCount"] = len(eligible)
        payload["totalAmount"] = round(sum(float(r.get("amount", 0) or 0) for r in eligible), 2)
    else:
        payload["reopenedAt"] = now_iso
    if existing:
        write_document("app_meta", doc_id, payload)
    else:
        create_document("app_meta", payload, doc_id=doc_id)
    get_budget.clear()
    load_transactions.clear()


@st.cache_data(ttl=180, show_spinner=False)
def get_active_month_preference(uid, default_month, valid_months):
    """Load the last selected month, or advance if today's month was already closed before this preference existed."""
    doc_id = f"{uid}_active_month_preference"
    try:
        saved = get_document("app_meta", doc_id) or {}
        stored_month = str(saved.get("month", "")).strip()
        if stored_month:
            month_key = stored_month
        else:
            month_key = default_month
            # Migration path for users who closed the current month before active-month
            # persistence was deployed: start them in the following month automatically.
            if get_month_closure(uid, default_month).get("closed"):
                year, month = map(int, default_month.split("-"))
                next_year, next_month = add_months(year, month, 1)
                next_key = f"{next_year}-{next_month:02d}"
                if next_key in valid_months:
                    month_key = next_key
    except Exception as exc:
        print(f"[MONTH_PREF] read failed: {type(exc).__name__}: {exc}", flush=True)
        month_key = default_month
    return month_key if month_key in valid_months else default_month


def set_active_month_preference(uid, month_key):
    """Persist the active month in Firestore so it survives a full page refresh."""
    doc_id = f"{uid}_active_month_preference"
    existing = get_document("app_meta", doc_id)
    payload = {
        "ownerUid": uid,
        "key": "active_month_preference",
        "month": month_key,
        "updatedAt": datetime.now(ZoneInfo("Europe/Istanbul")).isoformat(timespec="seconds"),
    }
    if existing:
        write_document("app_meta", doc_id, payload)
    else:
        create_document("app_meta", payload, doc_id=doc_id)
    print(f"[MONTH_PREF] saved month={month_key}", flush=True)
    get_active_month_preference.clear()


def render_category_summary(source_df, heading, empty_message):
    """Show category/merchant totals in always-visible labels and tables; no hover/click needed."""
    section("🧾", heading, "Tutarlar grafikte ve tabloda doğrudan görünür; üzerine gelmek gerekmez.")
    if source_df is None or source_df.empty:
        st.info(empty_message)
        return
    frame = source_df.copy()
    amount_col = "amount" if "amount" in frame.columns else ("Tutar (TL)" if "Tutar (TL)" in frame.columns else None)
    category_col = "category" if "category" in frame.columns else ("Ana Kategori" if "Ana Kategori" in frame.columns else None)
    merchant_col = "merchant" if "merchant" in frame.columns else ("İşletme" if "İşletme" in frame.columns else None)
    subcategory_col = "subcategory" if "subcategory" in frame.columns else ("Alt Kategori" if "Alt Kategori" in frame.columns else None)
    type_col = "transactionType" if "transactionType" in frame.columns else ("İşlem Türü" if "İşlem Türü" in frame.columns else None)
    if amount_col is None or category_col is None:
        st.info(empty_message)
        return
    frame["__amount"] = pd.to_numeric(frame[amount_col], errors="coerce").fillna(0.0)
    frame["__category"] = frame[category_col].fillna("Diğer").astype(str).replace("", "Diğer")
    frame["__merchant"] = frame[merchant_col].fillna("Bilinmeyen işletme").astype(str).replace("", "Bilinmeyen işletme") if merchant_col else "Bilinmeyen işletme"
    frame["__subcategory"] = frame[subcategory_col].fillna("").astype(str) if subcategory_col else ""
    frame["__type"] = frame[type_col].fillna("").astype(str).str.strip().str.lower() if type_col else ""
    payment_types = {"payment", "card_payment", "kart ödemesi", "kart odemesi", "quick_total", "quick_expense"}
    general_sum_rows = frame[frame["__type"].isin({"quick_total", "quick_expense"})]
    general_sum = float(general_sum_rows["__amount"].sum()) if not general_sum_rows.empty else 0.0
    spend = frame[~frame["__type"].isin(payment_types)].copy()
    if spend.empty:
        c1, c2 = st.columns(2)
        c1.metric("Ekstre / sınıflandırılmış işlem toplamı", money(0))
        c2.metric("Genel toplam kaydı", money(general_sum))
        st.info(empty_message)
        return
    category_summary = (spend.groupby("__category", as_index=False)
                        .agg(amount=("__amount", "sum"), transaction_count=("__amount", "size"))
                        .sort_values("amount", ascending=False))
    total_net = float(spend["__amount"].sum())
    c1, c2, c3 = st.columns(3)
    c1.metric("Net harcama toplamı", money(total_net))
    c2.metric("Kategori sayısı", f"{len(category_summary)}")
    c3.metric("İşlem sayısı", f"{len(spend)}")
    if not general_sum_rows.empty:
        st.caption(f"Kart/işletme ayrıntısı olmayan genel toplam kaydı ayrıca: {money(general_sum)} · Kategori ve işletme toplamına katılmadı.")

    # Compact charts with visible labels, backed by tables below for exact values.
    chart_left, chart_right = st.columns([0.9, 1.1], gap="large")
    with chart_left:
        st.markdown("#### Kategori tutarları")
        cat_plot = category_summary.head(10).sort_values("amount", ascending=True).copy()
        cat_plot["Tutar etiketi"] = cat_plot["amount"].map(money)
        fig = px.bar(cat_plot, x="amount", y="__category", text="Tutar etiketi", orientation="h",
                     template="plotly_dark", color_discrete_sequence=["#6388d2"])
        max_cat = max([abs(float(x)) for x in cat_plot["amount"]] or [0])
        fig.update_traces(textposition="outside", textfont=dict(color="#ffffff", size=11), cliponaxis=False,
                          hovertemplate="%{y}<br>%{text}<extra></extra>")
        fig.update_layout(height=max(230, min(390, 30 * len(cat_plot) + 60)),
                          margin=dict(l=0, r=95, t=5, b=5), xaxis_title="TL", yaxis_title="",
                          showlegend=False, font=dict(color="#edf4ff", size=11),
                          xaxis=dict(range=[min(0, float(cat_plot["amount"].min())), max_cat * 1.45 if max_cat else 1]))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    merchant_summary = (spend.groupby(["__category", "__merchant", "__subcategory"], as_index=False)
                        .agg(amount=("__amount", "sum"), transaction_count=("__amount", "size"))
                        .sort_values("amount", ascending=False))
    with chart_right:
        st.markdown("#### İşletme tutarları · ilk 12")
        merch_plot = merchant_summary.head(12).copy().sort_values("amount", ascending=True)
        merch_plot["Tutar etiketi"] = merch_plot["amount"].map(money)
        merch_plot["Etiket"] = merch_plot["__merchant"].astype(str).str.slice(0, 28)
        fig = px.bar(merch_plot, x="amount", y="Etiket", text="Tutar etiketi", orientation="h",
                     template="plotly_dark", color_discrete_sequence=["#43bda6"])
        max_merch = max([abs(float(x)) for x in merch_plot["amount"]] or [0])
        fig.update_traces(textposition="outside", textfont=dict(color="#ffffff", size=10), cliponaxis=False,
                          hovertemplate="%{y}<br>%{text}<extra></extra>")
        fig.update_layout(height=max(260, min(430, 29 * len(merch_plot) + 60)),
                          margin=dict(l=0, r=100, t=5, b=5), xaxis_title="TL", yaxis_title="",
                          showlegend=False, font=dict(color="#edf4ff", size=10),
                          xaxis=dict(range=[min(0, float(merch_plot["amount"].min())), max_merch * 1.45 if max_merch else 1]))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    visible_categories = pd.DataFrame({
        "Kategori": category_summary["__category"],
        "Toplam (TL)": category_summary["amount"].map(money),
        "İşlem adedi": category_summary["transaction_count"].astype(int),
    })
    with st.expander("Tüm kategorileri listele", expanded=True):
        st.dataframe(visible_categories, hide_index=True, width="stretch", height=min(370, 42 + 36 * len(visible_categories)))
    visible_merchants = pd.DataFrame({
        "Kategori": merchant_summary["__category"],
        "İşletme": merchant_summary["__merchant"],
        "Alt kırılım": merchant_summary["__subcategory"].replace("", "—"),
        "Toplam (TL)": merchant_summary["amount"].map(money),
        "İşlem adedi": merchant_summary["transaction_count"].astype(int),
    })
    with st.expander("Tüm işletmeleri listele", expanded=False):
        st.dataframe(visible_merchants, hide_index=True, width="stretch", height=min(430, 42 + 36 * len(visible_merchants)))


@st.cache_data(ttl=60, show_spinner=False)
def list_documents(collection, uid, limit=1000, filters=None):
    """Read a collection, optionally applying a server-side equality filter."""
    if collection not in COLLECTIONS:
        raise ValueError("İzin verilmeyen koleksiyon.")
    query = {"from": [{"collectionId": collection}], "limit": limit}
    if filters:
        field, value = next(iter(filters.items()))
        query["where"] = {"fieldFilter": {
            "field": {"fieldPath": str(field)}, "op": "EQUAL",
            "value": to_fs_value(value),
        }}
    response = fs_request("POST", f"{FS_ROOT}:runQuery", json={"structuredQuery": query})
    rows = []
    for item in response or []:
        doc = item.get("document")
        if not doc:
            continue
        row = from_fs_fields(doc.get("fields", {}))
        row["id"] = doc["name"].rsplit("/", 1)[-1]
        rows.append(row)
    return rows


def budget_id(uid, month_key):
    return f"{uid}_{month_key}"


@st.cache_data(ttl=90, show_spinner=False)
def get_budget(uid, month_key):
    # Normal path: one document GET, not a download of the whole budget collection.
    target_id = budget_id(uid, month_key)
    exact = get_document("monthly_budgets", target_id)
    if exact:
        return exact
    # Compatibility fallback for older records with non-deterministic IDs.
    rows = list_documents("monthly_budgets", uid, limit=1000, filters={"month": month_key})
    if len(rows) > 1:
        print(f"[BUDGET_LOAD] duplicate month documents month={month_key} ids={[str(row.get('id', '')) for row in rows]}", flush=True)
    return rows[0] if rows else None


def save_budget(uid, month_key, data):
    print(f"[BUDGET_SAVE] start month={month_key}", flush=True)
    closure = get_month_closure(uid, month_key)
    print(f"[BUDGET_SAVE] month-close check complete closed={bool(closure.get('closed'))}", flush=True)
    if closure.get("closed"):
        raise RuntimeError(f"{month_label_tr(month_key)} ayı kapalı. Değişiklik için önce Ekstre İçe Aktar bölümünden ayı yeniden aç.")
    payload = {
        "ownerUid": uid, "month": month_key, "income": data.get("income", {}),
        "expenses": data.get("expenses", {}), "notes": data.get("notes", ""),
        "removedExpenses": sorted(set(str(x) for x in data.get("removedExpenses", []) if str(x).strip())),
        "updatedAt": datetime.now(ZoneInfo("Europe/Istanbul")).isoformat(timespec="seconds"),
    }
    # Preserve optional debt and ek ders metadata unless explicitly updated.
    if "debtMeta" in data:
        payload["debtMeta"] = data["debtMeta"]
    if "ekDersMeta" in data:
        payload["ekDersMeta"] = data["ekDersMeta"]
    doc_id = budget_id(uid, month_key)
    # Upsert the deterministic monthly document. A first-time save must CREATE it;
    # PATCH against a missing document can fail or leave default values in use.
    existing_document = get_document("monthly_budgets", doc_id)
    if existing_document:
        print(f"[BUDGET_SAVE] Firestore PATCH start collection=monthly_budgets doc={doc_id}", flush=True)
        saved_document = write_document("monthly_budgets", doc_id, payload)
    else:
        print(f"[BUDGET_SAVE] Firestore CREATE start collection=monthly_budgets doc={doc_id}", flush=True)
        saved_document = create_document("monthly_budgets", payload, doc_id=doc_id)
    print("[BUDGET_SAVE] Firestore write complete; checking returned document", flush=True)
    # A successful Firestore PATCH returns the saved document. Compare it with the
    # submitted budget so the UI won't report success if the write did not persist.
    if isinstance(saved_document, dict) and saved_document.get("fields"):
        persisted = from_fs_fields(saved_document.get("fields", {}))
        if persisted.get("month") != month_key:
            raise RuntimeError("Firebase kaydı doğrulanamadı: ay bilgisi eşleşmiyor.")
        if persisted.get("expenses") != payload.get("expenses", {}):
            raise RuntimeError("Firebase yanıtındaki kart tutarları girilen tutarla eşleşmiyor.")
        print("[BUDGET_SAVE] returned document verified", flush=True)
    get_budget.clear()
    # The PATCH response is the saved document. Only do a direct GET if the API omits fields.
    if not (isinstance(saved_document, dict) and saved_document.get("fields")):
        verified_doc = get_document("monthly_budgets", doc_id)
        if not verified_doc:
            raise RuntimeError(f"Firebase bütçe kaydını doğrulayamadı (belge: {doc_id}).")
        if verified_doc.get("expenses", {}) != payload.get("expenses", {}):
            raise RuntimeError("Firebase'den okunan kart tutarları girilen tutarla eşleşmiyor.")
    print("[BUDGET_SAVE] persisted document verified", flush=True)


def propagate_income_to_future_months(uid, from_month_key, new_income, month_options):
    future_months = [m for m in month_options if m > from_month_key]
    if not future_months:
        return 0, 0

    existing_budgets = list_documents("monthly_budgets", uid, limit=1000)
    budget_by_month = {}
    for row in existing_budgets:
        month_val = str(row.get("month", "")).strip()
        if not month_val:
            continue
        if month_val not in budget_by_month or str(row.get("id", "")) == budget_id(uid, month_val):
            budget_by_month[month_val] = row

    meta_docs = list_documents("app_meta", uid, limit=1000)
    closed_months = set()
    closure_prefix = f"{uid}_month_closure_"
    for doc in meta_docs:
        if not doc.get("closed"):
            continue
        doc_id = str(doc.get("id", ""))
        key = str(doc.get("key", ""))
        month_val = str(doc.get("month", "")).strip()
        if not month_val and doc_id.startswith(closure_prefix):
            month_val = doc_id[len(closure_prefix):]
        if month_val and (
            key == "month_closure"
            or key.startswith("month_closure_")
            or doc_id == month_closure_doc_id(uid, month_val)
        ):
            closed_months.add(month_val)

    now_iso = datetime.now(ZoneInfo("Europe/Istanbul")).isoformat(timespec="seconds")
    writes = []
    skipped_closed = 0
    for m in future_months:
        if m in closed_months:
            skipped_closed += 1
            continue
        base = budget_by_month.get(m) or default_budget(m)
        payload = {
            "ownerUid": uid,
            "month": m,
            "income": dict(new_income),
            "expenses": dict(base.get("expenses", {}) or {}),
            "notes": base.get("notes", ""),
            "removedExpenses": sorted(set(str(x) for x in (base.get("removedExpenses", []) or []) if str(x).strip())),
            "updatedAt": now_iso,
        }
        if "debtMeta" in base:
            payload["debtMeta"] = base["debtMeta"]
        if "ekDersMeta" in base:
            payload["ekDersMeta"] = base["ekDersMeta"]
        doc_path = f"{FS_DOC_ROOT}/monthly_budgets/{budget_id(uid, m)}"
        writes.append({"update": {"name": doc_path, "fields": to_fs_fields(payload)}})

    for start in range(0, len(writes), 400):
        fs_request("POST", f"{FS_ROOT}:commit", json={"writes": writes[start:start + 400]})
    clear_firestore_caches()
    return len(writes), skipped_closed


@st.cache_data(ttl=90, show_spinner=False)
def load_transactions(uid, month_key=None, limit=1000):
    if month_key:
        # Fetch only this period instead of downloading the complete transaction history.
        month_rows = list_documents("transactions", uid, limit=limit, filters={"month": month_key})
        statement_rows = list_documents("transactions", uid, limit=limit, filters={"statementMonth": month_key})
        merged = {str(row.get("id", "")): row for row in month_rows}
        merged.update({str(row.get("id", "")): row for row in statement_rows})
        rows = list(merged.values())
    else:
        rows = list_documents("transactions", uid, limit=limit)
    rows.sort(key=lambda row: (str(row.get("date", "")), str(row.get("createdAt", ""))), reverse=True)
    return rows


@st.cache_data(ttl=90, show_spinner=False)
def load_collection(uid, collection, limit=1000):
    rows = list_documents(collection, uid, limit=limit)
    rows.sort(key=lambda row: str(row.get("updatedAt", row.get("createdAt", ""))), reverse=True)
    return rows


def safe_load_collection(uid, collection, limit=1000):
    """A modül, bir koleksiyon izin/kurallar hatası yüzünden tüm uygulamayı çökertmesin."""
    try:
        return load_collection(uid, collection, limit=limit)
    except Exception as exc:
        already = st.session_state.setdefault("collection_errors_shown", set())
        if collection not in already:
            st.error(f"'{collection}' koleksiyonuna erişilemedi. Firebase → Firestore → Rules içinde bu koleksiyon için güvenlik kuralı yayımlanmış olmalı.")
            with st.expander("Teknik ayrıntı", expanded=False):
                st.code(str(exc))
            already.add(collection)
        return []


def stable_dedupe_key(row):
    source_id = str(row.get("sourceRowId", "")).strip()
    if source_id:
        raw = "|".join([source_id, str(row.get("statementMonth", row.get("month", ""))), str(row.get("card", ""))])
    else:
        raw = "|".join([
            str(row.get("date", "")), str(row.get("month", "")),
            f"{float(row.get('amount', 0)):.2f}", re.sub(r"\s+", " ", str(row.get("description", "")).strip().lower()),
            str(row.get("card", "")), str(row.get("owner", "")), str(row.get("createdAt", "")),
        ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def add_transaction(uid, row):
    row = dict(row)
    target_month = str(row.get("statementMonth") or row.get("month") or "")[:7]
    if target_month and get_month_closure(uid, target_month).get("closed"):
        raise RuntimeError(f"{month_label_tr(target_month)} ayı kapalı. Yeni işlem için önce ayı yeniden aç.")
    row["ownerUid"] = uid
    row["createdAt"] = datetime.utcnow().isoformat(timespec="seconds")
    row["dedupeKey"] = stable_dedupe_key(row)
    # Match only the candidate dedupe key instead of scanning up to 1,000 rows.
    existing = list_documents("transactions", uid, limit=1, filters={"dedupeKey": row["dedupeKey"]})
    if existing:
        return False
    create_document("transactions", row)
    load_transactions.clear()
    return True


def seed_historical_statements(uid):
    """İlk girişte, depodaki onaylı tarihsel Axess verisini bir kez Firestore'a aktarır."""
    marker_key = "axess_history_2026_v1"
    markers = list_documents("app_meta", uid, limit=100)
    if any(x.get("key") == marker_key for x in markers):
        return {"status": "already", "saved": 0}

    data_path = Path(__file__).with_name("data") / "Axess_Gecmis_Ekstre_Aktarim.xlsx"
    if not data_path.exists():
        return {"status": "missing", "saved": 0}

    current_rows = list_documents("transactions", uid, limit=1000)
    existing_ids = {str(x.get("id", "")) for x in current_rows}
    existing_keys = {str(x.get("dedupeKey", "")) for x in current_rows}
    cards = list_documents("cards", uid, limit=100)
    existing_card_names = {str(x.get("name", "")).strip() for x in cards}

    df = pd.read_excel(data_path, sheet_name="İşlemler")
    included = df[ df["Dahil"].fillna(False).astype(bool) ].copy()
    now_iso = datetime.utcnow().isoformat(timespec="seconds")
    writes = []
    transaction_count = 0
    card_names = sorted({str(x).strip() for x in included.get("Kart", pd.Series(dtype=str)).dropna() if str(x).strip()})

    for name in card_names:
        if name in existing_card_names:
            continue
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower() or hashlib.sha256(name.encode()).hexdigest()[:12]
        doc_id = f"{uid}_{slug}"
        # Kesim/ödeme günleri başlangıç değeridir; Kartlar ve Ekstreler ekranından değiştirilebilir.
        card = {"ownerUid": uid, "name": name, "bank": "Axess", "owner": "Belirsiz",
                "cutoffDay": 7, "dueDay": 17, "updatedAt": now_iso}
        writes.append({"create": {"name": f"{FS_ROOT}/cards/{doc_id}", "fields": to_fs_fields(card)}})

    for _, r in included.iterrows():
        dt = parse_date(r.get("İşlem Tarihi"))
        amount = parse_amount_generic(r.get("Tutar (TL)"))
        desc = str(r.get("Açıklama", "")).strip()
        month = str(r.get("Ekstre Ayı", ""))[:7]
        source_id = str(r.get("sourceRowId", "")).strip()
        card = str(r.get("Kart", "Axess Fiziksel")).strip() or "Axess Fiziksel"
        if not dt or amount is None or not desc or not re.fullmatch(r"\d{4}-\d{2}", month):
            continue
        category = str(r.get("Ana Kategori", "Diğer"))
        if category not in CATEGORIES: category = "Diğer"
        owner = str(r.get("Harcama Sahibi", "Belirsiz"))
        if owner not in OWNERS: owner = "Belirsiz"
        row = {
            "ownerUid": uid, "date": dt, "calendarMonth": dt[:7], "month": month, "statementMonth": month,
            "amount": float(amount), "description": desc, "category": category,
            "merchant": str(r.get("İşletme", "")).strip()[:100] or clean_merchant(desc),
            "subcategory": str(r.get("Alt Kategori", "")).strip()[:100], "owner": owner,
            "card": card, "transactionType": str(r.get("İşlem Türü", "purchase")),
            "sourceRowId": source_id, "sourceFile": str(r.get("Dosya", "Axess geçmiş ekstreleri")),
            "reviewNotes": str(r.get("Kontrol", "") or ""), "amountConfidence": str(r.get("Tutar Güveni", "")),
            "createdAt": now_iso,
        }
        row["dedupeKey"] = stable_dedupe_key(row)
        doc_id = "hist_" + hashlib.sha256(f"{month}|{source_id}|{card}".encode("utf-8")).hexdigest()[:40]
        if doc_id in existing_ids or row["dedupeKey"] in existing_keys:
            continue
        writes.append({"create": {"name": f"{FS_ROOT}/transactions/{doc_id}", "fields": to_fs_fields(row)}})
        existing_ids.add(doc_id)
        existing_keys.add(row["dedupeKey"])
        transaction_count += 1

    # Firestore Commit accepts at most 500 writes per request. Create deterministic IDs
    # and a marker only after data batches finish, so an interrupted run can resume safely.
    for start in range(0, len(writes), 400):
        fs_request("POST", f"{FS_ROOT}:commit", json={"writes": writes[start:start+400]})
    marker_id = f"{uid}_{marker_key}"
    create_document("app_meta", {"ownerUid": uid, "key": marker_key, "savedTransactions": transaction_count,
                                  "completedAt": now_iso}, doc_id=marker_id)
    clear_firestore_caches()
    return {"status": "imported", "saved": transaction_count}


def default_budget(month_key):
    # Only the current known budget is prefilled. Earlier months stay blank until the user enters history.
    if month_key < "2026-10":
        return {"income": {}, "expenses": {}, "notes": "Geçmiş ay; gerçekleşen tutarları girin."}
    year, month = map(int, month_key.split("-"))
    emin = 85300 if (year, month) >= (2027, 4) else 71500
    colendi = 9103 if (year, month) <= (2027, 3) else 0
    if (year, month) >= (2027, 1):
        my_salary = 74596
        my_ek_ders = round(76 * 220.03, 2)
    else:
        my_salary = 73800
        my_ek_ders = 19800
    return {
        "income": {"Sizin Maaş": my_salary, "Eş Maaş": 73200, "Sizin Ek Ders": my_ek_ders, "Eş Ek Ders": 20800},
        "expenses": {"Akbank Kredi Kartı F": 47200, "Akbank A": 25300, "Ziraat A": 0, "İşbank F": 5750, "Eminevim": emin, "Colendi": colendi},
        "notes": "Başlangıç tutarlarıdır; her ayın gerçek tutarlarını ayrı kaydedin."
    }

# ---------- Transaction categories / merchant normalisation ----------
def norm(s):
    s = str(s or "").upper()
    replacements = str.maketrans({"İ":"I", "I":"I", "ı":"I", "Ş":"S", "ş":"S", "Ğ":"G", "ğ":"G", "Ü":"U", "ü":"U", "Ö":"O", "ö":"O", "Ç":"C", "ç":"C"})
    s = s.translate(replacements)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9]+", " ", s)).strip()


def merchant_info(description):
    n = norm(description)
    # Brand/chain mapping first, so Market can be broken down into A101, BİM, Migros, etc.
    rules = [
        (r"\bA101\b|A101KANUNI|A101 SOGUTLU", "Market", "A101", "Market zinciri"),
        (r"\bBIM\b|BIMAS|BIMH|BIMV|BIM P", "Market", "BİM", "Market zinciri"),
        (r"MIGROS|MJET|MONEY PAY|MIGROSONE", "Market", "Migros", "Migros / MJet"),
        (r"\bSOK\b|SOK IGL|SOK 11|SOK 35", "Market", "ŞOK", "Market zinciri"),
        (r"CARREFOUR", "Market", "CarrefourSA", "Market zinciri"),
        (r"DIA GROSS", "Market", "DİA Gross", "Gross market"),
        (r"HALKTAN", "Market", "Halktan", "Market zinciri"),
        (r"HAS GIDA|HASGIDA|OZPAS GIDA|FİLENOVA PARK|FILENOVA PARK", "Market", "Gıda marketi", "Market"),
        (r"SEYIDOGLU MANAV|MORSALKIM MANAV|SEBZE VE MEYVE|MANAV", "Market", "Manav", "Manav / sebze-meyve"),
        (r"EBEBEK", "Çocuk", "ebebek", "Çocuk mağazası"),
        (r"ECZANE|ECZANESI|PHARMACY|DEVA ECZ", "Sağlık", "Eczane", "Eczane"),
        (r"ARAS ELEKTRIK", "Faturalar", "Aras Elektrik", "Elektrik"),
        (r"DOGUGAZ|DOGU GAZ", "Faturalar", "Doğugaz", "Doğalgaz"),
        (r"TURKNET", "Faturalar", "TurkNet", "İnternet"),
        (r"VODAFONE", "Faturalar", "Vodafone", "Telefon"),
        (r"TURK TELEKOM|AVEA", "Faturalar", "Türk Telekom", "Telefon"),
        (r"SHELL", "Ulaşım", "Shell", "Akaryakıt"),
        (r"PETROL|OPET|PETROLOFISI|PETROL OFISI|ARIPAK AKARYAKIT|AGAYAR PETROL|ZARA PETROL|ISLEYENLER PETROL", "Ulaşım", "Akaryakıt istasyonu", "Akaryakıt"),
        (r"OBILET|OBILET BILISIM", "Ulaşım / Seyahat", "Obilet", "Otobüs bileti"),
        (r"TREN|OTOBUS|THY|PEGASUS|AIRLINES", "Ulaşım / Seyahat", "Ulaşım işletmesi", "Seyahat"),
        (r"LCW|LC WAIKIKI|LCWAIKIKI|LOWAIKIKI|LOVAIKIKI|LO WAIKIKI", "Giyim", "LC Waikiki", "Giyim"),
        (r"BOYNER", "Giyim", "Boyner", "Giyim"),
        (r"ZARA|FLO MAGAZACILIK|FLO MAGAZA", "Giyim", "Giyim mağazası", "Giyim"),
        (r"SOFUOGLU IC GIYIM", "Giyim", "Sofuoğlu İç Giyim", "Giyim"),
        (r"GRATIS", "Kişisel bakım", "Gratis", "Kozmetik"),
        (r"TRENDYOL", "Online alışveriş", "Trendyol", "E-ticaret"),
        (r"HEPSIPAY|HEPSIBU|HEPSIBURADA", "Online alışveriş", "Hepsiburada", "E-ticaret"),
        (r"AMAZON|IYZICO", "Online alışveriş", "Amazon", "E-ticaret"),
        (r"CICEKSEPETI", "Online alışveriş", "Çiçeksepeti", "E-ticaret"),
        (r"GOOGLE.*YOUTUBE|GOOGLE.*YOUTUBE", "Dijital abonelik / Oyun", "YouTube", "Abonelik"),
        (r"GOOGLE|CLASH OF CLANS", "Dijital abonelik / Oyun", "Google Play", "Dijital içerik"),
        (r"APPLE.COM|APPLE", "Dijital abonelik / Oyun", "Apple", "Dijital içerik"),
        (r"YEMEKSEPETI", "Restoran / Yemek", "Yemeksepeti", "Yemek siparişi"),
        (r"CAFE|COFFEE|KAHVE|KOKOREC|LOKANT|RESTORAN|RESTAURANT|PASTANE|PASTANESI|SIMIT SARAY|CIGKOFTE|CIGERC|MADO|DONDURMA|BURGER|PIZZA|LEZZET|BABA CAY|LUI COFFEE|VIENNA COFFEE|UNLU MAMUL|UNLUMAMUL|BOREK|KOFTECI|KEBAP|DURUM|ZURNA|BUFE|KASAP|KURUYEMIS|SOMUNCU BABA|QUESTAY CAFFEE", "Restoran / Yemek", "Yeme-İçme işletmesi", "Restoran / kafe / yemek"),
        (r"KIRTASIYE|BASIN YAYIN|KITAP|EGITIM VE UYGULAMA|AKADEMI", "Eğitim / Kırtasiye", "Kırtasiye / eğitim", "Eğitim"),
        (r"KUYUM|ALTIN|TAKI", "Kişisel alışveriş", "Kuyumcu", "Takı"),
        (r"MADAME COCO|EV TEKSTILI|EV GERECLERI", "Ev / Yaşam", "Ev ve yaşam mağazası", "Ev / yaşam"),
        (r"BURULAS", "Ulaşım", "BURULAŞ", "Toplu taşıma"),
        (r"ZIPIRLAND|FUNKY PARK|PARTI PARTY", "Çocuk", "Çocuk / eğlence", "Eğlence"),
        (r"GENC ELEKTRIK|UCLER ELEKTRONIK|FATIH HIRDAVAT", "Ev / Yaşam", "Elektrik / hırdavat", "Ev / bakım"),
        (r"RUS PAZARI", "Market", "Rus Pazarı", "Yerel market"),
        (r"GOZDE KURUYEMIS|SENGUL ARMADA KURUYEMIS", "Market", "Kuruyemişçi", "Kuruyemiş"),
        (r"OTO|OTOMOTIV|LASTIK|ARAC|BAKIM ONAR", "Ulaşım", "Otomotiv / servis", "Araç bakım"),
        (r"VERGI DAIRE|TAPU VE KADASTRO|TAPU HARCI", "Resmi ödeme", "Vergi / tapu", "Resmi ödeme"),
        (r"FATURA ODEME UCRETI|FATURA ODEME UCETI|ODEME UCRETI", "Bankacılık ücreti", "Banka ücreti", "Ücret"),
        (r"GIDA|MARKET|SUPERMARKET|BAKKAL|GROSS|PAZARI", "Market", "Yerel market", "Market"),
    ]
    for pattern, category, merchant, subcategory in rules:
        if re.search(pattern, n):
            return category, merchant, subcategory, "Yüksek"
    cleaned = clean_merchant(description)
    return "Diğer", cleaned, "İşletme kontrolü", "Kontrol"


def clean_merchant(description):
    s = str(description or "")
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"\b(?:IGDIR|GDIR|BURSA|ISTANBUL|ERZURUM|SIVAS|VAN|AGRI|TOKAT|TUR|TR)\b", "", s, flags=re.I)
    s = re.sub(r"\b\d{5,}\b", "", s)
    s = re.sub(r"\s+", " ", s).strip(" -_/.,")
    return s[:75] or "Bilinmeyen işletme"


def parse_amount_token(token):
    raw = str(token or "").strip().replace("(-)", "").rstrip("-)")
    if not raw:
        return None, "Yok"
    if re.fullmatch(r"\d{1,3},\d{3}\d{2}", raw):
        digits = raw.replace(",", "")
        try:
            return float(f"{int(digits[:-2])}.{digits[-2:]}"), "Kontrol"
        except ValueError:
            return None, "Yok"
    if "," in raw and "." in raw:
        try: return float(raw.replace(",", "")), "Yüksek"
        except ValueError: pass
    if "," in raw and "." not in raw:
        if re.search(r",\d{2}$", raw):
            try: return float(raw.replace(".", "").replace(",", ".")), "Orta"
            except ValueError: pass
        try: return float(raw.replace(",", "")), "Orta"
        except ValueError: pass
    if "." in raw:
        try: return float(raw), "Yüksek"
        except ValueError: pass
    digits = re.sub(r"\D", "", raw)
    if len(digits) >= 3:
        try: return float(f"{int(digits[:-2])}.{digits[-2:]}"), "Kontrol"
        except ValueError: pass
    return None, "Yok"


def extract_current_amount(rest):
    # Current installment is the first amount after the installment marker, not the original principal.
    installment_pos = re.search(r"taksit(?:\s*-\s*iade|-iade)?\s+(.+)$", rest, flags=re.I)
    if installment_pos:
        tail = installment_pos.group(1)
        tokens = re.findall(AMOUNT_TOKEN_RE, tail)
        formatted = [tok for tok in tokens if "." in tok or re.search(r",\d{2}$", tok)]
        chosen = formatted[0] if formatted else (tokens[0] if tokens else None)
        if chosen:
            return parse_amount_token(chosen)[0], chosen, parse_amount_token(chosen)[1]
    tokens = re.findall(AMOUNT_TOKEN_RE, rest)
    if not tokens:
        return None, "", "Yok"
    # Tesseract sometimes reads the separate chip-points column after the amount; ignore a tiny trailing value.
    if len(tokens) >= 2:
        last_value, _ = parse_amount_token(tokens[-1])
        prev_value, _ = parse_amount_token(tokens[-2])
        if last_value is not None and prev_value is not None and last_value <= 2.0 and prev_value >= 10.0:
            tokens = tokens[:-1]
    token = tokens[-1]
    amount, confidence = parse_amount_token(token)
    return amount, token, confidence


def should_exclude_statement_line(description):
    n = norm(description)
    # Card payments and loyalty-points adjustments are not new merchant spending.
    if ("TESEKKUR" in n and ("INTERNET" in n or "ODEME" in n or "ODEMEN" in n)):
        return "Kredi kartı borcu ödemesi (harcama değil)"
    if "CHIP PARA ILE ODEME" in n or "EKSIK KALAN CHIP PARA" in n:
        return "Chip-para düzeltmesi (harcama değil)"
    if "TAPU VE KADASTRO" in n or "TAPU HARCI" in n or "TAPU HARCLARI" in n:
        return "Tapu harcı (kullanıcı talebiyle hariç)"
    if "VERGI DAIRE" in n and "TAKSIT" in n and ("83 600" in n or "25 000" in n):
        return "Yüksek tutarlı vergi dairesi taksiti (tapu harcı olarak hariç)"
    return ""


def parse_statement_pdf(pdf_bytes, filename, statement_month_override=None, card_name="Axess Platinum"):
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except Exception as exc:
        raise RuntimeError("PDF OCR bileşenleri eksik. packages.txt ve requirements.txt dağıtıma eklenmeli.") from exc
    statement_month = statement_month_override
    stem_match = re.search(r"(\d{2})[._-](\d{2})[._-](20\d{2})", filename)
    if not statement_month and stem_match:
        statement_month = f"{stem_match.group(3)}-{stem_match.group(2)}"
    if not statement_month:
        statement_month = datetime.today().strftime("%Y-%m")
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    rows, excluded = [], []
    virtual_card = False
    row_num = 0
    for page_index in range(min(3, len(doc))):
        page = doc[page_index]
        pix = page.get_pixmap(matrix=fitz.Matrix(2.4, 2.4), alpha=False)
        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        text = pytesseract.image_to_string(image, lang="tur+eng", config="--psm 6")
        for line in text.splitlines():
            if "SANAL KART HARCAMALARI" in norm(line):
                virtual_card = True
                continue
            match = re.match(r"^\s*(\d{1,2}/\d{1,2}/20\d{2})\s+(.+)$", line)
            if not match:
                continue
            row_num += 1
            raw_date, rest = match.group(1), match.group(2).strip()
            exclusion = should_exclude_statement_line(rest)
            # OCR is not reliable for all merchant-name fields; retain the source line and allow review before save.
            try:
                day, month, year = [int(x) for x in raw_date.split("/")]
                transaction_date = date(year, month, day).isoformat()
            except Exception:
                continue
            source_row_id = f"{filename}|p{page_index+1}|r{row_num}"
            if exclusion:
                excluded.append({"Dosya": filename, "Ekstre Ayı": statement_month, "Tarih": transaction_date, "Açıklama": rest, "Hariç Tutma Nedeni": exclusion})
                continue
            amount, amount_raw, amount_confidence = extract_current_amount(rest)
            if amount is None:
                excluded.append({"Dosya": filename, "Ekstre Ayı": statement_month, "Tarih": transaction_date, "Açıklama": rest, "Hariç Tutma Nedeni": "Tutar okunamadı; inceleme gerekli"})
                continue
            is_refund = "IADE" in norm(rest) or "(-)" in rest or "(-}" in rest
            if is_refund:
                amount = -abs(amount)
            category, merchant, subcategory, category_conf = merchant_info(rest)
            transaction_type = "refund" if is_refund else ("installment" if "TAKSIT" in norm(rest) else ("fee" if "FATURA ODEME UCRETI" in norm(rest) else "purchase"))
            review_notes = []
            if amount_confidence == "Kontrol": review_notes.append("OCR tutarında noktalama eksik; kontrol et")
            if category_conf == "Kontrol": review_notes.append("Kategori/işletme sınıflandırması kontrolü")
            rows.append({
                "Ekstre Ayı": statement_month,
                "İşlem Tarihi": transaction_date,
                "Açıklama": rest,
                "Tutar (TL)": round(float(amount), 2),
                "Ana Kategori": category,
                "İşletme": merchant,
                "Alt Kategori": subcategory,
                "Harcama Sahibi": "Belirsiz",
                "Kart": card_name + (" - Sanal" if virtual_card else " - Fiziksel"),
                "İşlem Türü": transaction_type,
                "Tutar Güveni": amount_confidence,
                "Kontrol": "; ".join(review_notes),
                "Dahil": amount_confidence != "Kontrol",
                "sourceRowId": source_row_id,
                "Dosya": filename,
            })
    return pd.DataFrame(rows), pd.DataFrame(excluded)


def parse_spreadsheet(uploaded, default_month):
    if uploaded.name.lower().endswith(".csv"):
        raw = pd.read_csv(uploaded)
    else:
        raw = pd.read_excel(uploaded)
    # Prepared import workbook / canonical headers.
    date_col = next((c for c in ["İşlem Tarihi", "Tarih", "date"] if c in raw.columns), None)
    desc_col = next((c for c in ["Açıklama", "description", "Dönem İçi İşlemler"] if c in raw.columns), None)
    amount_col = next((c for c in ["Tutar (TL)", "Tutar", "amount"] if c in raw.columns), None)
    if not date_col or not desc_col or not amount_col:
        raise ValueError("Dosyada tarih, açıklama ve tutar sütunları bulunamadı. Hazırlanmış aktarım şablonunu kullanın.")
    out = pd.DataFrame()
    out["İşlem Tarihi"] = raw[date_col].map(parse_date)
    out["Açıklama"] = raw[desc_col].astype(str)
    out["Tutar (TL)"] = raw[amount_col].map(parse_amount_generic)
    out["Ekstre Ayı"] = raw["Ekstre Ayı"].astype(str) if "Ekstre Ayı" in raw.columns else default_month
    out["Ana Kategori"] = raw["Ana Kategori"] if "Ana Kategori" in raw.columns else "Diğer"
    out["İşletme"] = raw["İşletme"] if "İşletme" in raw.columns else out["Açıklama"].map(lambda x: merchant_info(x)[1])
    out["Alt Kategori"] = raw["Alt Kategori"] if "Alt Kategori" in raw.columns else "İşletme kontrolü"
    out["Harcama Sahibi"] = raw["Harcama Sahibi"] if "Harcama Sahibi" in raw.columns else "Belirsiz"
    out["Kart"] = raw["Kart"] if "Kart" in raw.columns else "Axess Platinum"
    out["İşlem Türü"] = raw["İşlem Türü"] if "İşlem Türü" in raw.columns else "purchase"
    out["Tutar Güveni"] = raw["Tutar Güveni"] if "Tutar Güveni" in raw.columns else "Kontrol et"
    out["Kontrol"] = raw["Kontrol"] if "Kontrol" in raw.columns else ""
    out["Dahil"] = raw["Dahil"] if "Dahil" in raw.columns else True
    out["sourceRowId"] = raw["sourceRowId"] if "sourceRowId" in raw.columns else [f"{uploaded.name}|row{i}" for i in range(len(raw))]
    out["Dosya"] = uploaded.name
    out = out.dropna(subset=["İşlem Tarihi", "Tutar (TL)"]).reset_index(drop=True)
    return out


def parse_date(value):
    if pd.isna(value): return None
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return pd.Timestamp(value).date().isoformat()
    text = str(value).strip()
    for dayfirst in (True, False):
        try: return pd.to_datetime(text, dayfirst=dayfirst, errors="raise").date().isoformat()
        except Exception: pass
    return None


def parse_amount_generic(value):
    if pd.isna(value): return None
    if isinstance(value, (int, float)): return float(value)
    s = str(value).strip().replace("TL", "").replace("₺", "").replace(" ", "")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else: s = s.replace(",", "")
    elif "," in s:
        s = s.replace(".", "").replace(",", ".")
    try: return float(s)
    except Exception: return None


def call_openai_json(prompt, model=None):
    api_key = str(AI.get("api_key", "")).strip()
    if not api_key:
        raise ValueError("Yapay zekâ API anahtarı eklenmemiş. Secrets'e [openai] api_key ekleyin ya da kurallı sınıflandırmayla devam edin.")
    model = model or str(AI.get("model", "gpt-4o-mini"))
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "temperature": 0, "response_format": {"type": "json_object"}, "messages": [
            {"role": "system", "content": "Finans ekstresi satırlarını dikkatle sınıflandır. Tutar veya tarih uydurma. Market altlarında A101, BİM, Migros, ŞOK gibi işletmeleri ayrı tut. Belirsizse Diğer ve düşük güven seç."},
            {"role": "user", "content": prompt},
        ]}, timeout=90,
    )
    if response.status_code >= 400:
        raise RuntimeError(f"Yapay zekâ API hatası ({response.status_code}): {response.text[:350]}")
    return json.loads(response.json()["choices"][0]["message"]["content"])


def ai_classify_dataframe(df):
    result = df.copy()
    # Keep requests modest; descriptions contain only merchant transaction rows, not account/profile details.
    for start in range(0, len(result), 50):
        part = result.iloc[start:start+50]
        rows = []
        for local_i, (_, r) in enumerate(part.iterrows()):
            rows.append({"index": local_i, "date": str(r.get("İşlem Tarihi", "")), "description": str(r.get("Açıklama", ""))[:130], "amount": float(r.get("Tutar (TL)", 0) or 0)})
        prompt = (
            "İşlemleri kategorize et. Yalnızca şu ana kategorilerden birini kullan: " + ", ".join(CATEGORIES) + ". "
            "Her satır için işletme adını normalleştir (ör. A101, BİM, Migros, ŞOK, Shell, TurkNet), alt kategoriyi belirt. "
            "Harcama sahibini açıklamadan çıkaramıyorsan Belirsiz yaz. JSON biçimi: {\"transactions\":[{\"index\":0,\"category\":\"Market\",\"merchant\":\"A101\",\"subcategory\":\"Market zinciri\",\"owner\":\"Belirsiz\",\"confidence\":\"yüksek|orta|düşük\"}]}. Girdiler: "
            + json.dumps(rows, ensure_ascii=False)
        )
        api_result = call_openai_json(prompt)
        mapping = {int(x.get("index", -1)): x for x in api_result.get("transactions", []) if isinstance(x, dict)}
        for local_i, idx in enumerate(part.index):
            item = mapping.get(local_i, {})
            category = item.get("category", result.at[idx, "Ana Kategori"])
            if category not in CATEGORIES: category = "Diğer"
            result.at[idx, "Ana Kategori"] = category
            if item.get("merchant"): result.at[idx, "İşletme"] = str(item["merchant"])[:80]
            if item.get("subcategory"): result.at[idx, "Alt Kategori"] = str(item["subcategory"])[:80]
            owner = item.get("owner", result.at[idx, "Harcama Sahibi"])
            if owner in OWNERS: result.at[idx, "Harcama Sahibi"] = owner
            confidence = item.get("confidence", "orta")
            old = str(result.at[idx, "Kontrol"] or "")
            if confidence == "düşük": result.at[idx, "Kontrol"] = (old + "; AI güveni düşük — kontrol et").strip("; ")
    return result


# ---------- App boot: public mode, no login/password ----------
if not API_KEY or not PROJECT_ID:
    st.title("💠 Aile Bütçe Merkezi")
    st.error("Firebase ayarları eksik. Streamlit Cloud → App settings → Secrets alanındaki [firebase] bölümünü kontrol edin.")
    st.code('[firebase]\\nproject_id = "aile-butce-takip-14da8"\\napi_key = "FIREBASE_WEB_APP_API_KEY"', language="toml")
    st.stop()

# Shared fixed identifier keeps newly-created records grouped together in this public app.
# Existing records are loaded without ownerUid filtering.
uid = "public-family-budget"
st.session_state["auth"] = {
    "uid": uid,
    "email": "Ortak erişim",
    "public_mode": True,
    "expires_at": float("inf"),
}
auth = current_auth()
# Geçmişte sağlanan 6 Axess ekstresi ilk girişte otomatik yüklenir; kullanıcıdan yeniden dosya seçmesi istenmez.
if not st.session_state.get("historical_seed_checked"):
    try:
        seed_result = seed_historical_statements(uid)
        st.session_state["historical_seed_checked"] = True
        if seed_result.get("status") == "imported" and seed_result.get("saved", 0):
            st.toast(f"Geçmiş ekstreler yüklendi: {seed_result['saved']} işlem.", icon="✅")
    except Exception as seed_exc:
        # The app can still show the underlying Firebase error below; don't hide it.
        st.session_state["historical_seed_error"] = str(seed_exc)
now = today_tr()
# Periods begin in October 2026 and run through December 2030.
month_options = [f"{year}-{month:02d}" for year in range(2026, 2031) for month in range(1, 13)
                 if year != 2026 or month >= 10]
year_options = list(range(2026, 2031))
months_by_year = {year: [month for month in range(1, 13)
                         if f"{year}-{month:02d}" in month_options] for year in year_options}
current_month = now.strftime("%Y-%m")
if current_month not in month_options:
    current_month = month_options[0]
PAGE_HOME = "Genel Bakış"
PAGE_BUDGET = "Bütçe ve Borçlar"
PAGE_IMPORT = "Ekstre İçe Aktar"
PAGE_CARDS = "Kartlar ve Ekstreler"
PAGE_ANALYSIS = "Harcama Analizi"
PAGE_COMPARE = "Ay Karşılaştırma"
PAGE_DATA = "Veri Yönetimi"
VALID_PAGES = {PAGE_HOME, PAGE_BUDGET}
if st.session_state.get("app_page") not in VALID_PAGES:
    st.session_state["app_page"] = PAGE_HOME
with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand">Aile Bütçe</div>'
        f'<div class="sidebar-sub">{html.escape(str(auth.get("email", "Ortak erişim")))}</div>',
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption("Menü")
    for nav_page in (PAGE_HOME, PAGE_BUDGET):
        if st.button(nav_page, key=f"nav_{nav_page}", width="stretch",
                     type="primary" if st.session_state["app_page"] == nav_page else "secondary"):
            st.session_state["app_page"] = nav_page
            st.rerun()
    st.divider()
    preferred_month = get_active_month_preference(uid, current_month, month_options)
    preferred_year, preferred_month_number = map(int, preferred_month.split("-"))
    st.session_state.setdefault("active_year", preferred_year)
    st.session_state.setdefault("active_month_number", preferred_month_number)

    def persist_active_month_preference():
        chosen_year = int(st.session_state.get("active_year", preferred_year))
        available = months_by_year.get(chosen_year, months_by_year[2026])
        chosen_number = int(st.session_state.get("active_month_number", available[0]))
        if chosen_number not in available:
            chosen_number = available[0]
            st.session_state["active_month_number"] = chosen_number
        try:
            set_active_month_preference(uid, f"{chosen_year}-{chosen_number:02d}")
            st.session_state.pop("active_month_preference_error", None)
        except Exception as pref_exc:
            st.session_state["active_month_preference_error"] = str(pref_exc)
            print(f"[MONTH_PREF] save failed: {type(pref_exc).__name__}: {pref_exc}", flush=True)

    st.caption("Dönem seçimi")
    selected_year = st.selectbox("Yıl", year_options, key="active_year",
                                 on_change=persist_active_month_preference,
                                 label_visibility="collapsed")
    available_month_numbers = months_by_year[selected_year]
    if st.session_state.get("active_month_number") not in available_month_numbers:
        st.session_state["active_month_number"] = available_month_numbers[0]
    selected_month_number = st.selectbox("Ay", available_month_numbers,
                                         format_func=lambda month: AYLAR_TR[month - 1],
                                         key="active_month_number",
                                         on_change=persist_active_month_preference,
                                         label_visibility="collapsed")
    selected_month = f"{selected_year}-{selected_month_number:02d}"
    st.caption("Ekim 2026 – Aralık 2030")
    if st.session_state.get("active_month_preference_error"):
        st.caption("Dönem tercihi kaydedilemedi:")
        st.code(st.session_state["active_month_preference_error"])
    st.divider()
    if st.button("Çıkış yap", width="stretch"):
        logout()
page = st.session_state["app_page"]

try:
    budget = get_budget(uid, selected_month) or default_budget(selected_month)
    removed_expenses = set(str(x) for x in (budget.get("removedExpenses", []) or []))
    budget["expenses"] = {
        str(name): amount for name, amount in (budget.get("expenses", {}) or {}).items()
        if str(name) not in removed_expenses
    }
    tx_rows = load_transactions(uid, selected_month)
    month_closure = get_month_closure(uid, selected_month)
    month_closed = bool(month_closure.get("closed"))
except Exception as exc:
    st.error(f"Firebase'e erişim başarısız: {exc}")
    st.info("Bu sürüm Firestore sorgularında yalnızca ownerUid alanını sunucu tarafında filtreler; böylece composite index hatası oluşmamalıdır. Kurallar yayımlandı mı ve API anahtarı doğru mu kontrol edin.")
    st.stop()

income = budget.get("income", {}) or {}
expenses = dict(budget.get("expenses", {}) or {})
# Eski isimleri yeni kart etiketlerine taşı; tutarlar kaybolmaz ve kullanıcı kaydettiğinde yeni adlarla saklanır.
LEGACY_EXPENSE_NAMES = {
    "Sizin Akbank": "Akbank Kredi Kartı F",
    "Eş Akbank": "Akbank A",
    "İş Bankası": "İşbank F",
    "Ziraat": "Ziraat A",
}
for old_name, new_name in LEGACY_EXPENSE_NAMES.items():
    if old_name in expenses:
        old_amount = expenses.pop(old_name)
        expenses.setdefault(new_name, old_amount)
# Kartlar önce, sabit borçlar sonra gösterilsin; tutarların kendisi değişmez.
CARD_EXPENSE_NAMES = ["Akbank Kredi Kartı F", "Akbank A", "Ziraat A", "İşbank F"]
FIXED_EXPENSE_NAMES = ["Eminevim", "Colendi"]
total_income = sum(float(v or 0) for v in income.values())
total_expenses = sum(float(v or 0) for v in expenses.values())
net_cash = total_income - total_expenses
month_label = month_label_tr(selected_month)
if month_closed and page != PAGE_HOME:
    st.warning(f"🔒 {month_label} kapalı. Bu dönemin bütçesi kilitli; düzeltme gerekiyorsa Ana sayfadaki Ayı yeniden aç düğmesini kullan.")

if page == PAGE_HOME:
    title_hero(month_label, "Aile gelirleri, kart borçları ve sabit ödemeler", closed=month_closed)
    render_payment_cycle_banner(selected_month)
    txdf = pd.DataFrame(tx_rows)
    statement_spend = 0.0
    if not txdf.empty and "amount" in txdf:
        txdf["amount"] = pd.to_numeric(txdf["amount"], errors="coerce").fillna(0)
        statement_spend = txdf[~txdf.get("transactionType", pd.Series(index=txdf.index, dtype=str)).astype(str).str.lower().isin(["payment", "card_payment", "kart ödemesi"])]["amount"].sum()

    card_expenses_total = sum(float(expenses.get(name, 0) or 0) for name in CARD_EXPENSE_NAMES if name in expenses)
    fixed_expenses_total = sum(float(v or 0) for k, v in expenses.items() if k not in CARD_EXPENSE_NAMES)
    if total_income > 0 and net_cash >= 0:
        net_meta = f"%{round((net_cash / total_income) * 100, 1):g} kalan".replace(".", ",")
        net_cls = "kpi-value kpi-value--pos"
    elif net_cash < 0:
        net_meta = "Bütçe açığı"
        net_cls = "kpi-value kpi-value--neg"
    else:
        net_meta = "Gelir bekleniyor"
        net_cls = "kpi-value"

    daily_info = resolve_daily_spending(uid, selected_month, net_cash, total_income)

    st.markdown(
        '<div class="kpi-grid">'
        f'<div class="kpi-card"><div class="kpi-label">Toplam gelir</div><div class="kpi-value">{money(total_income)}</div><div class="kpi-meta">{len(income)} gelir kalemi</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Planlanan ödemeler</div><div class="kpi-value">{money(total_expenses)}</div><div class="kpi-meta">Kart {money(card_expenses_total)} · Sabit {money(fixed_expenses_total)}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Planlanan kalan</div><div class="{net_cls}">{money(net_cash)}</div><div class="kpi-meta">{net_meta}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Günlük harcama tutarı</div><div class="{daily_info["css_class"]}">{daily_info["display_value"]}</div><div class="kpi-meta">{daily_info["meta"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Kart harcaması</div><div class="kpi-value">{money(statement_spend)}</div><div class="kpi-meta">Ekstre / hızlı kayıt</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        section("", "Hızlı tutar", "Seçili kartın aylık borcunu doğrudan güncelle")
        quick_cards = safe_load_collection(uid, "cards")
        quick_card_names = [str(c.get("name", "")).strip() for c in quick_cards if str(c.get("name", "")).strip()]
        # Varsayılan kartlar Firestore'da henüz kayıtlı olmasalar bile hızlı seçimde görünür.
        default_quick_cards = ["Akbank Kredi Kartı F", "Akbank A", "Ziraat A", "İşbank F"]
        quick_card_options = list(dict.fromkeys(default_quick_cards + quick_card_names))
        preference_key = "quick_card_preference"

        # Kart seçimi Firestore'da saklanır ve kullanıcı değiştirene kadar korunur.
        if not st.session_state.get("quick_card_preference_loaded"):
            try:
                preference_doc = get_document("app_meta", f"{uid}_quick_card_preference")
                saved_card = str((preference_doc or {}).get("card", quick_card_options[0]))
            except Exception:
                saved_card = quick_card_options[0]
            if saved_card not in quick_card_options:
                quick_card_options.append(saved_card)
            st.session_state[preference_key] = saved_card
            st.session_state["quick_card_preference_loaded"] = True

        def persist_quick_card_preference():
            selected_card = st.session_state.get(preference_key, quick_card_options[0])
            doc_id = f"{uid}_quick_card_preference"
            payload = {"ownerUid": uid, "key": "quick_card_preference", "card": selected_card,
                       "updatedAt": datetime.utcnow().isoformat(timespec="seconds")}
            try:
                existing_preference = get_document("app_meta", doc_id)
                if existing_preference:
                    write_document("app_meta", doc_id, payload)
                else:
                    create_document("app_meta", payload, doc_id=doc_id)
                st.session_state.pop("quick_card_preference_error", None)
            except Exception as exc:
                st.session_state["quick_card_preference_error"] = str(exc)

        # Varsayılan davranış kartın mevcut aylık tutarını düzenlemektir.
        # Kart veya ay değiştiğinde ilgili kayıttaki mevcut değer otomatik doldurulur.
        selected_card_for_prefill = st.session_state.get(preference_key, quick_card_options[0])
        quick_amount_context = f"{selected_month}|{selected_card_for_prefill}"
        if st.session_state.get("_quick_card_amount_context") != quick_amount_context:
            current_card_amount = float(expenses.get(selected_card_for_prefill, 0) or 0)
            if current_card_amount.is_integer():
                st.session_state["quick_card_total_amount_text"] = str(int(current_card_amount))
            else:
                st.session_state["quick_card_total_amount_text"] = f"{current_card_amount:.2f}".rstrip("0").rstrip(".")
            st.session_state["_quick_card_amount_context"] = quick_amount_context

        quick_mode = st.radio(
            "Ne kaydedeceksin?",
            ["Kart toplamını güncelle", "Genel harcama toplamı ekle"],
            horizontal=True,
            index=0,
            key="quick_total_mode_v8",
            help="İlk seçenek seçili kartın bu aya ait borç/ekstre toplamını değiştirir; yeni harcama satırı oluşturmaz. İkinci seçenek kart ayrımı olmayan bir genel toplam kaydı ekler.",
        )

        if quick_mode == "Kart toplamını güncelle":
            quick_a, quick_b = st.columns([1.15, 1.5])
            with quick_a:
                quick_card = st.selectbox(
                    "Kart / hesap",
                    quick_card_options,
                    key=preference_key,
                    on_change=persist_quick_card_preference,
                )
            with quick_b:
                # A text field avoids number_input's separate "Enter to apply" step and forced .00.
                quick_amount_text = st.text_input(
                    "Güncel kart borcu (TL)", key="quick_card_total_amount_text",
                    placeholder="Örn. 54000",
                )
            st.caption(f"Seçili ay: {month_label} · Mevcut tutar: {money(expenses.get(quick_card, 0))} · Yalnızca {quick_card} kalemi güncellenir")
            if st.button("Kart borcunu güncelle", type="primary", width="stretch", key="quick_update_card_total", disabled=month_closed):
                try:
                    raw_amount = str(quick_amount_text or "").strip().replace("₺", "").replace("TL", "").replace("tl", "").replace(" ", "")
                    if not raw_amount:
                        raise ValueError("Lütfen kart borcu tutarını girin.")
                    if "," in raw_amount and "." in raw_amount:
                        # Turkish: 54.000,50; English: 54,000.50
                        if raw_amount.rfind(",") > raw_amount.rfind("."):
                            raw_amount = raw_amount.replace(".", "").replace(",", ".")
                        else:
                            raw_amount = raw_amount.replace(",", "")
                    elif "," in raw_amount:
                        if re.fullmatch(r"\d{1,3}(,\d{3})+", raw_amount):
                            raw_amount = raw_amount.replace(",", "")
                        elif re.fullmatch(r"\d+,\d{1,2}", raw_amount):
                            raw_amount = raw_amount.replace(",", ".")
                        else:
                            raise ValueError("Tutarı 54000, 54.000 veya 54.000,50 biçiminde girin.")
                    elif "." in raw_amount:
                        if re.fullmatch(r"\d{1,3}(\.\d{3})+", raw_amount):
                            raw_amount = raw_amount.replace(".", "")
                        elif re.fullmatch(r"\d+\.\d{1,2}", raw_amount):
                            pass
                        else:
                            raise ValueError("Tutarı 54000, 54.000 veya 54.000,50 biçiminde girin.")
                    quick_amount = float(raw_amount)
                    if quick_amount < 0:
                        raise ValueError("Kart borcu negatif olamaz.")
                    updated_expenses = dict(expenses)
                    updated_expenses[quick_card] = quick_amount
                    with st.status("Kart borcu kaydediliyor…", expanded=True) as save_status:
                        save_status.write("Ayın kapanış durumu kontrol ediliyor.")
                        save_budget(uid, selected_month, {
                            "income": income,
                            "expenses": updated_expenses,
                            "notes": budget.get("notes", ""),
                            "removedExpenses": sorted(removed_expenses - {quick_card}),
                            "debtMeta": budget.get("debtMeta", {}) or {},
                            "ekDersMeta": budget.get("ekDersMeta", {}) or {},
                        })
                        save_status.update(label="Kart borcu Firebase'e kaydedildi.", state="complete", expanded=False)
                    display_amount = f"{quick_amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                    if display_amount.endswith(",00"):
                        display_amount = display_amount[:-3]
                    st.success(f"{quick_card} borcu {month_label} için {display_amount} TL olarak güncellendi.")
                    st.rerun()
                except Exception as exc:
                    print(f"[BUDGET_SAVE] failed: {type(exc).__name__}: {exc}", flush=True)
                    st.error(f"Kart borcu kaydedilemedi ({type(exc).__name__}): {exc}")
        else:
            st.caption("Bu alan yalnızca kart ayrımı olmayan genel toplam kaydı ekler. Ayrıntılı ekstrede aynı tutar varsa iki kez sayılmaması için yalnızca bir yöntemi kullan.")
            quick_general_amount = st.number_input(
                "Genel harcama toplamı (TL)", min_value=0.01, value=100.0,
                step=100.0, format="%.2f", key="quick_general_total_amount_v8",
            )
            if st.button("Genel toplam kaydını ekle", type="primary", width="stretch", key="quick_save_general_total_v8", disabled=month_closed):
                today = today_tr()
                row = {
                    "date": today.isoformat(), "calendarMonth": today.strftime("%Y-%m"),
                    "month": today.strftime("%Y-%m"), "statementMonth": today.strftime("%Y-%m"),
                    "amount": float(quick_general_amount),
                    "description": "Genel toplam harcama (ayrıntısız)",
                    "category": "Toplam harcama", "merchant": "Genel toplam",
                    "subcategory": "Toplu tutar kaydı", "owner": "Belirsiz",
                    "card": "Genel toplam (kart ayrımı yok)",
                    "transactionType": "quick_total", "sourceRowId": "",
                }
                try:
                    add_transaction(uid, row)
                    st.success(f"{money(quick_general_amount)} genel toplam kaydı eklendi.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Genel toplam kaydedilemedi: {exc}")

    if st.session_state.get("quick_card_preference_error"):
        st.caption("Kart tercihi bu oturumda korundu ancak kalıcı kaydedilemedi. Firestore Rules içinde app_meta koleksiyonuna erişimi kontrol edin.")

    section("", "Gelir ve ödeme planı", f"{month_label} dağılımı")
    if income or expenses:
        def _build_plan_rows(items_dict, total_val, bar_color_fn):
            sorted_items = sorted(((str(k), float(v or 0)) for k, v in items_dict.items()), key=lambda x: x[1], reverse=True)
            if not sorted_items:
                return '<div class="small-muted">Kayıt yok</div>'
            max_val = max((v for _, v in sorted_items), default=1.0) or 1.0
            rows_html = []
            for name, val in sorted_items:
                pct = max(2, min(100, round((val / max_val) * 100))) if val > 0 else 0
                color = bar_color_fn(name)
                rows_html.append(
                    '<div class="plan-row">'
                    f'<div class="plan-row-top"><span class="plan-row-name">{html.escape(name)}</span>'
                    f'<span class="plan-row-val">{money(val)}</span></div>'
                    f'<div class="plan-bar-track"><div class="plan-bar-fill" style="width:{pct}%;background:{color}"></div></div>'
                    '</div>'
                )
            return "".join(rows_html)

        inc_rows_html = _build_plan_rows(income, total_income, lambda _: "var(--accent)")
        exp_rows_html = _build_plan_rows(
            expenses,
            total_expenses,
            lambda n: "#60a5fa" if n in CARD_EXPENSE_NAMES else "#94a3b8",
        )
        st.markdown(
            '<div class="plan-grid">'
            f'<div class="plan-card"><div class="plan-card-head"><span class="plan-card-title">Gelirler</span><span class="plan-card-total">{money(total_income)}</span></div>{inc_rows_html}</div>'
            f'<div class="plan-card"><div class="plan-card-head"><span class="plan-card-title">Ödemeler</span><span class="plan-card-total">{money(total_expenses)}</span></div>{exp_rows_html}</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        all_items = [{"Tür": "Gelir", "Kalem": k, "Tutar (TL)": float(v or 0)} for k, v in income.items()]
        all_items += [{"Tür": "Ödeme", "Kalem": k, "Tutar (TL)": float(v or 0)} for k, v in expenses.items()]
        bd = pd.DataFrame(all_items)
        bd["Tutar etiketi"] = bd["Tutar (TL)"].map(money)
        fig = px.bar(
            bd, x="Tutar (TL)", y="Kalem", color="Tür", text="Tutar etiketi",
            orientation="h", barmode="group", template="plotly_dark", height=max(260, min(420, 28 * len(bd) + 60)),
            color_discrete_map={"Gelir": "#34d399", "Ödeme": "#60a5fa"},
        )
        fig.update_traces(textposition="outside", textfont=dict(color="#f1f5f9", size=11), cliponaxis=False)
        x_max = float(bd["Tutar (TL)"].max()) if not bd.empty else 0
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=96, t=8, b=8), legend_title_text="",
            legend=dict(font=dict(color="#cbd5e1", size=11)),
            xaxis_title="", yaxis_title="", font=dict(color="#cbd5e1", size=11),
            xaxis=dict(range=[0, x_max * 1.38 if x_max else 1], gridcolor="rgba(255,255,255,0.06)", tickfont=dict(color="#94a3b8", size=11)),
            yaxis=dict(categoryorder="total ascending", tickfont=dict(color="#cbd5e1", size=11)),
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    else:
        st.info("Bu ayın bütçesini Bütçe ve Borçlar bölümünden girebilirsin.")

    # Month close controls live on Home; statement-specific modules are no longer exposed.
    current_month_statements = [
        s for s in safe_load_collection(uid, "statements")
        if str(s.get("month", "")) == selected_month
    ]
    closed_card_statements = [
        s for s in current_month_statements
        if s.get("closed") or s.get("status") in ["Kesildi", "Ödendi"]
    ]
    with st.expander(f"Dönem kapanışı · {month_label} ({'Kapalı' if month_closed else 'Açık'})", expanded=month_closed):
        st.caption(
            f"{len(closed_card_statements)} kart ekstresi daha önce kapatılmış · "
            "Gelir ve kart tutarlarını kontrol ettikten sonra ayı kapatabilirsin"
        )
        if month_closed:
            st.success(f"{month_label} kapalı. Bütçe ve yeni harcama kayıtları kilitli.")
            if st.button("Ayı yeniden aç", key=f"home_reopen_month_{selected_month}", width="stretch"):
                try:
                    set_month_closure(uid, selected_month, False)
                    for statement in current_month_statements:
                        if statement.get("closed") or statement.get("status") in ["Kesildi", "Ödendi"]:
                            sid = statement.get("id") or f"{uid}_{selected_month}_{re.sub(r'[^a-zA-Z0-9]+','-',str(statement.get('card','Kart'))).strip('-').lower()}"
                            write_document("statements", sid, {
                                "ownerUid": uid, "month": selected_month,
                                "card": str(statement.get("card", "")),
                                "status": "Açık", "closed": False,
                                "updatedAt": datetime.utcnow().isoformat(timespec="seconds")
                            })
                    st.success(f"{month_label} yeniden açıldı.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Ay yeniden açılamadı: {exc}")
        else:
            confirm_month_close_home = st.checkbox(
                f"{month_label} için tutarları kontrol ettim; ayı kapatmaya hazırım.",
                key=f"home_confirm_month_close_{selected_month}"
            )
            if st.button(
                "Ayı kapat", key=f"home_close_month_{selected_month}",
                type="primary", width="stretch", disabled=not confirm_month_close_home
            ):
                try:
                    set_month_closure(uid, selected_month, True, tx_rows)
                    # After closing a month, advance the active period to the next month.
                    year, month = map(int, selected_month.split("-"))
                    next_year, next_month = add_months(year, month, 1)
                    next_month_key = f"{next_year}-{next_month:02d}"
                    if next_month_key in month_options:
                        set_active_month_preference(uid, next_month_key)
                        next_year, next_month_number = map(int, next_month_key.split("-"))
                        st.session_state["active_year"] = next_year
                        st.session_state["active_month_number"] = next_month_number
                    st.success(f"{month_label} kapatıldı. Aktif dönem sonraki aya alındı.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Ay kapatılamadı: {exc}")
    # Kategori özetleri Ekstre İçe Aktar bölümünde gösterilir; işlem defteri Genel Bakıştan kaldırıldı.

elif page == PAGE_BUDGET:
    title_hero(month_label, "Aylık gelirler, kart borçları ve sabit ödemeler", closed=month_closed)
    render_payment_cycle_banner(selected_month)
    if st.session_state.get("budget_save_notice"):
        st.success(st.session_state.pop("budget_save_notice"))
    if month_closed:
        st.warning(f"🔒 {month_label} ayı kapalı. Bütçe değerlerini değiştirmek için önce Ana sayfadan ayı yeniden aç.")
    if selected_month < "2026-10":
        st.info("Bu geçmiş ay için bütçe kaydı yoksa sıfırdan girebilirsin. Başka ayların kayıtları değişmez.")

    saved_ek_ders_meta = budget.get("ekDersMeta", {}) or {}
    meta_session_key = f"ek_ders_meta_{selected_month}"
    if meta_session_key not in st.session_state:
        st.session_state[meta_session_key] = dict(saved_ek_ders_meta)
    active_ek_ders_meta = st.session_state[meta_session_key]
    with st.expander("🧮 Ek ders hesapla (Saat × Birim ücret)", expanded=False):
        ek_col1, ek_col2, ek_col3 = st.columns(3)
        with ek_col1:
            unit_rate = st.number_input(
                "Birim ücret (TL/saat)",
                min_value=0.0,
                value=float(active_ek_ders_meta["unitRate"] if "unitRate" in active_ek_ders_meta else 220.03),
                step=1.0,
                format="%.2f",
                key=f"ek_unit_rate_{selected_month}",
                disabled=month_closed,
            )
        with ek_col2:
            my_hours = st.number_input(
                "Sizin ek ders (saat)",
                min_value=0.0,
                value=float(active_ek_ders_meta["myHours"] if "myHours" in active_ek_ders_meta else 76),
                step=1.0,
                format="%.1f",
                key=f"ek_my_hours_{selected_month}",
                disabled=month_closed,
            )
        with ek_col3:
            spouse_hours = st.number_input(
                "Eş ek ders (saat)",
                min_value=0.0,
                value=float(active_ek_ders_meta.get("spouseHours", 0) or 0),
                step=1.0,
                format="%.1f",
                key=f"ek_spouse_hours_{selected_month}",
                disabled=month_closed,
            )
        my_calc = round(float(my_hours) * float(unit_rate), 2)
        spouse_calc = round(float(spouse_hours) * float(unit_rate), 2)
        calc_parts = [f"Sizin ek ders: **{money(my_calc)}** ({my_hours:g} saat × {money(unit_rate)})"]
        if spouse_hours > 0:
            calc_parts.append(f"Eş ek ders: **{money(spouse_calc)}** ({spouse_hours:g} saat × {money(unit_rate)})")
        st.caption(" · ".join(calc_parts))
        if st.button("↘ Hesaplananı gelirlere aktar", key=f"apply_ek_ders_{selected_month}", disabled=month_closed):
            if my_hours > 0:
                st.session_state[f"inc_{selected_month}_Sizin Ek Ders"] = float(my_calc)
            if spouse_hours > 0:
                st.session_state[f"inc_{selected_month}_Eş Ek Ders"] = float(spouse_calc)
            st.session_state[meta_session_key] = {
                "unitRate": round(float(unit_rate), 2),
                "myHours": float(my_hours),
                "spouseHours": float(spouse_hours),
            }
            st.session_state["budget_save_notice"] = (
                "Hesaplanan ek ders tutarı Gelirler alanına aktarıldı. "
                "Kalıcı kayıt için 'Bu ayın bütçesini kaydet' düğmesine bas."
            )
            st.rerun()

    with st.form("combined_budget_form", border=True):
        section("💰", "Gelirler", "Aylık gelirleri gir")
        display_income = dict(income)
        for calc_income_name in ("Sizin Ek Ders", "Eş Ek Ders"):
            if calc_income_name not in display_income and f"inc_{selected_month}_{calc_income_name}" in st.session_state:
                display_income[calc_income_name] = st.session_state[f"inc_{selected_month}_{calc_income_name}"]
        new_income = dict(display_income)
        existing_income = list(display_income.items())
        for i, (name, amount) in enumerate(existing_income):
            cols = st.columns([2, 1])
            inc_key = f"inc_{selected_month}_{name}"
            st.session_state.setdefault(inc_key, float(amount or 0))
            with cols[0]:
                new_income[name] = st.number_input(name, min_value=0.0, step=100.0, key=inc_key)
            with cols[1]:
                st.caption("TL / ay")
        add_income_name = st.text_input("➕ Yeni gelir kalemi", placeholder="Örn. sınav görevi")
        add_income_value = st.number_input("Yeni gelir tutarı (TL)", min_value=0.0, step=100.0, key="add_income_amount_combined")
        st.markdown("---")
        section("🧾", "Borçlar ve aylık ödemeler", "Kart borçları solda, sabit ödemeler sağda. F = Fatih, A = Asiye.")
        new_expenses = dict(expenses)
        active_cards = [name for name in CARD_EXPENSE_NAMES if name in expenses]
        active_fixed = [name for name in FIXED_EXPENSE_NAMES if name in expenses]
        other_expenses = [(name, amount) for name, amount in expenses.items()
                          if name not in CARD_EXPENSE_NAMES and name not in FIXED_EXPENSE_NAMES]
        expense_left, expense_right = st.columns(2, gap="large")
        with expense_left:
            if active_cards:
                st.markdown("#### 💳 Kredi kartları")
                for name in active_cards:
                    amount = float(expenses.get(name, 0) or 0)
                    new_expenses[name] = st.number_input(
                        f"{name} (TL)", min_value=0.0, value=amount, step=100.0,
                        key=f"exp_{selected_month}_{name}"
                    )
            else:
                st.caption("Bu ay için tanımlı kredi kartı kalemi yok.")
        with expense_right:
            if active_fixed:
                st.markdown("#### 🏠 Krediler ve sabit ödemeler")
                for name in active_fixed:
                    amount = float(expenses.get(name, 0) or 0)
                    new_expenses[name] = st.number_input(
                        f"{name} (TL)", min_value=0.0, value=amount, step=100.0,
                        key=f"exp_{selected_month}_{name}"
                    )
            if other_expenses:
                st.markdown("#### 📌 Diğer giderler")
                for name, amount in other_expenses:
                    new_expenses[name] = st.number_input(
                        f"{name} (TL)", min_value=0.0, value=float(amount or 0), step=100.0,
                        key=f"exp_{selected_month}_{name}"
                    )
        with st.expander("➕ Yeni borç / gider kalemi ekle", expanded=False):
            add_expense_name = st.text_input("Kalem adı", placeholder="Örn. yeni kredi kartı veya taksit")
            add_expense_value = st.number_input("Aylık tutar (TL)", min_value=0.0, step=100.0, key="add_expense_amount_combined")
        notes = st.text_area("Ay notu", value=budget.get("notes", ""), placeholder="İsteğe bağlı ay notu")
        apply_income_to_future = st.checkbox(
            "📅 Bu gelirleri sonraki aylara da uygula",
            value=False,
            key=f"apply_income_future_{selected_month}",
            help="Seçili aydan sonraki açık ayların gelirlerini de günceller; gider ve kart borçlarına dokunmaz.",
            disabled=month_closed,
        )
        submitted = st.form_submit_button("💾 Bu ayın bütçesini kaydet", type="primary", width="stretch", disabled=month_closed)
    if submitted:
        if add_income_name.strip():
            added_inc_name = add_income_name.strip()
            new_income[added_inc_name] = add_income_value
            st.session_state[f"inc_{selected_month}_{added_inc_name}"] = float(add_income_value)
        removed_expense_names = set(removed_expenses)
        if add_expense_name.strip():
            if add_expense_name.strip() in new_expenses:
                st.warning("Bu isimde bir kalem var; mevcut kalemi güncelle.")
            else:
                new_expenses[add_expense_name.strip()] = add_expense_value
                removed_expense_names.discard(add_expense_name.strip())
        try:
            # Keep explicit removals so default values cannot reappear on the next rerun.
            save_budget(uid, selected_month, {
                "income": new_income,
                "expenses": new_expenses,
                "notes": notes,
                "removedExpenses": sorted(removed_expense_names),
                "debtMeta": budget.get("debtMeta", {}) or {},
                "ekDersMeta": st.session_state.get(meta_session_key, budget.get("ekDersMeta", {}) or {}),
            })
            if apply_income_to_future:
                updated_count, skipped_count = propagate_income_to_future_months(
                    uid, selected_month, new_income, month_options
                )
                for m in month_options:
                    if m > selected_month:
                        prefix = f"inc_{m}_"
                        for k in [k for k in st.session_state.keys() if k.startswith(prefix)]:
                            st.session_state.pop(k, None)
                notice = f"{month_label} bütçesi kaydedildi; sonraki {updated_count} açık ayın gelirleri de güncellendi."
                if skipped_count:
                    notice += f" ({skipped_count} kapalı ay atlandı.)"
                st.session_state["budget_save_notice"] = notice
                st.success(notice)
            else:
                notice = f"{month_label} bütçesi kaydedildi."
                st.session_state["budget_save_notice"] = notice
                st.success(notice)
            st.rerun()
        except Exception as exc:
            st.error(f"Kaydedilemedi: {exc}")
    if expenses:
        st.divider()
        section("🗑️", "Borç / gider kalemi kaldır", "Seçtiğin kalem yalnızca bu ayın bütçesinden tamamen silinir.")
        remove_col, remove_action_col = st.columns([2.2, 1], vertical_alignment="bottom")
        with remove_col:
            delete_expense_name = st.selectbox(
                "Kaldırılacak kalem", options=sorted(expenses.keys()),
                key=f"delete_expense_{selected_month}",
            )
        with remove_action_col:
            remove_clicked = st.button(
                "Kalemi sil", type="secondary", width="stretch",
                key=f"delete_expense_button_{selected_month}",
                disabled=month_closed,
            )
        if remove_clicked:
            remaining_expenses = {name: amount for name, amount in expenses.items()
                                  if name != delete_expense_name}
            removed_expense_names = sorted(removed_expenses | {delete_expense_name})
            try:
                save_budget(uid, selected_month, {
                    "income": income, "expenses": remaining_expenses,
                    "notes": budget.get("notes", ""),
                    "removedExpenses": removed_expense_names,
                    "debtMeta": budget.get("debtMeta", {}) or {},
                    "ekDersMeta": budget.get("ekDersMeta", {}) or {},
                })
                # Verify the just-saved state before reporting success.
                get_budget.clear()
                saved_check = get_budget(uid, selected_month) or {}
                saved_expenses = saved_check.get("expenses", {}) or {}
                saved_removed = set(saved_check.get("removedExpenses", []) or [])
                if delete_expense_name in saved_expenses or delete_expense_name not in saved_removed:
                    raise RuntimeError("Kayıt doğrulamasında silinen kalem hâlâ bulundu. Lütfen tekrar deneyin.")
                st.session_state.pop(f"exp_{selected_month}_{delete_expense_name}", None)
                st.session_state.pop(f"delete_expense_{selected_month}", None)
                st.success(f"{delete_expense_name} bu ayın bütçesinden kaldırıldı.")
                st.rerun()
            except Exception as exc:
                st.error(f"Kalem silinemedi: {exc}")
    budget_daily_info = resolve_daily_spending(uid, selected_month, net_cash, total_income)
    ci1, ci2, ci3, ci4 = st.columns(4)
    ci1.metric("Toplam gelir", money(total_income))
    ci2.metric("Planlanan ödeme", money(total_expenses))
    ci3.metric("Kalan planlanan nakit", money(net_cash))
    ci4.metric("Günlük harcama tutarı", budget_daily_info["display_value"], help=budget_daily_info["meta"])
    st.caption("Bu ekran Genel Bakış'taki aylık tutarlarla aynı kaydı kullanır; ayrı bir Borçlar ve Ödemeler modülü yoktur. Geçmiş ayları seçerek geriye dönük bütçe girebilirsin.")

elif page == "📥 Ekstre İçe Aktar":
    title_hero("Ekstre merkezi", "Ekstreleri yükle, kategori ve işletme toplamlarını doğrudan gör, dönem sonunda ayı kapat.")

    # The amount tables stay visible on this page; users do not need to click charts to see values.
    import_summary_df = pd.DataFrame(tx_rows)
    render_category_summary(import_summary_df, f"{month_label} kategori özeti", "Bu ay için henüz ekstre işlemi yok. Ekstreyi yükleyip kaydettikten sonra kategori ve işletme tutarları burada görünür.")

    section("🔒", "Ay kapanışı", f"Seçili dönem: {month_label}")
    current_month_statements = [s for s in safe_load_collection(uid, "statements") if str(s.get("month", "")) == selected_month]
    closed_card_statements = [s for s in current_month_statements if s.get("closed") or s.get("status") in ["Kesildi", "Ödendi"]]
    st.caption(f"Bu dönemde {len(closed_card_statements)} kart ekstresi kapalı. Kart ekstrelerini kontrol edip ardından ayı kapatabilirsin.")
    if month_closed:
        st.warning(f"🔒 {month_label} kapalı. Yeni ekstre aktarımı ve bütçe değişiklikleri engellendi.")
        if st.button("🔓 Ayı yeniden aç", key=f"reopen_month_{selected_month}", width="stretch"):
            try:
                set_month_closure(uid, selected_month, False)
                # Reopening the month also reopens its per-card statements so corrections/imports can proceed.
                for statement in current_month_statements:
                    if statement.get("closed") or statement.get("status") in ["Kesildi", "Ödendi"]:
                        sid = statement.get("id") or f"{uid}_{selected_month}_{re.sub(r'[^a-zA-Z0-9]+','-',str(statement.get('card','Kart'))).strip('-').lower()}"
                        write_document("statements", sid, {"ownerUid": uid, "month": selected_month, "card": str(statement.get("card", "")), "status": "Açık", "closed": False, "updatedAt": datetime.utcnow().isoformat(timespec="seconds")})
                st.success(f"{month_label} yeniden açıldı. Gerekli düzeltmeleri yapıp kapatabilirsin.")
                st.rerun()
            except Exception as exc:
                st.error(f"Ay yeniden açılamadı: {exc}")
    else:
        st.caption("Kart ekstrelerini ve kategori toplamlarını kontrol ettikten sonra ayı kapat. Kapanınca bu döneme yeni ekstre aktarılamaz, bütçe ve kart toplamları değiştirilemez; gerekirse yeniden açabilirsin.")
        confirm_month_close = st.checkbox(
            f"{month_label} ekstrelerini kontrol ettim; ayı kapatmaya hazırım.",
            key=f"confirm_month_close_{selected_month}",
        )
        if st.button("🔒 Ayı kapat", key=f"close_month_{selected_month}", type="primary", width="stretch", disabled=not confirm_month_close):
            try:
                set_month_closure(uid, selected_month, True, tx_rows)
                # After closing a month, advance the active period to the next month.
                year, month = map(int, selected_month.split("-"))
                next_year, next_month = add_months(year, month, 1)
                next_month_key = f"{next_year}-{next_month:02d}"
                if next_month_key in month_options:
                    set_active_month_preference(uid, next_month_key)
                st.success(f"{month_label} kapatıldı. Aktif dönem sonraki aya alındı.")
                st.rerun()
            except Exception as exc:
                st.error(f"Ay kapatılamadı: {exc}")

    st.divider()
    st.warning("PDF ekstreleri OCR ile okunur. Tutarı otomatik doğrulanamayan satırlar varsayılan olarak işaretli değildir; kontrol etmeden içe aktarma. Tapu harçları, bilinen vergi dairesi taksitleri, kart borcu ödemeleri ve chip-para düzeltmeleri otomatik hariç bırakılır.")
    col1, col2 = st.columns([1.1, 1])
    registered_cards_for_import = safe_load_collection(uid, "cards")
    registered_names_for_import = [str(c.get("name", "")).strip() for c in registered_cards_for_import if c.get("name")]
    with col1:
        statement_month_fallback = st.selectbox("Dosya adından dönem bulunamazsa kullanılacak ekstre ayı", month_options, index=month_options.index(selected_month))
        if registered_names_for_import:
            card_choice_import = st.selectbox("Ekstre hangi karta ait?", registered_names_for_import + ["➕ Listede olmayan kart"], key="import_card_choice")
            if card_choice_import == "➕ Listede olmayan kart":
                card_name = st.text_input("Yeni kartın adı (Kartlar ve Ekstreler bölümünden de ekleyebilirsin)", value="Axess Platinum")
            else:
                card_name = card_choice_import
        else:
            card_name = st.text_input("Kart adı", value="Axess Platinum")
            st.caption("Kartı önce Kartlar ve Ekstreler bölümünden kaydedersen kesim düğmesi ve kart sahibi takibiyle eşleşir.")
    with col2:
        if AI.get("api_key"):
            st.success("Yapay zekâ sınıflandırması hazır.")
        else:
            st.info("Yapay zekâ anahtarı henüz eklenmemiş; kurallı sınıflandırma kullanılacak.")
    uploads = st.file_uploader("Bir veya birden fazla ekstre seç", type=["pdf", "csv", "xlsx", "xls"], accept_multiple_files=True, disabled=month_closed)
    if uploads and not month_closed and st.button("🔎 Dosyaları oku ve önizleme oluştur", type="primary", width="stretch", disabled=month_closed):
        frames, excluded_frames, parse_errors = [], [], []
        progress = st.progress(0, text="Dosyalar hazırlanıyor...")
        card_owner_default = next((str(c.get("owner", "Belirsiz")) for c in registered_cards_for_import if str(c.get("name", "")).strip() == card_name), "Belirsiz")
        for idx, uploaded in enumerate(uploads):
            try:
                if uploaded.name.lower().endswith(".pdf"):
                    frame, excluded = parse_statement_pdf(uploaded.getvalue(), uploaded.name, None, card_name)
                    if not frame.empty:
                        frame["Kart"] = card_name
                        if card_owner_default in OWNERS:
                            frame.loc[frame["Harcama Sahibi"] == "Belirsiz", "Harcama Sahibi"] = card_owner_default
                    frames.append(frame)
                    if not excluded.empty: excluded_frames.append(excluded)
                else:
                    frame = parse_spreadsheet(uploaded, statement_month_fallback)
                    if "Kart" in frame: frame["Kart"] = frame["Kart"].replace("", card_name)
                    else: frame["Kart"] = card_name
                    if card_owner_default in OWNERS and "Harcama Sahibi" in frame:
                        frame.loc[frame["Harcama Sahibi"] == "Belirsiz", "Harcama Sahibi"] = card_owner_default
                    frames.append(frame)
            except Exception as exc:
                parse_errors.append(f"{uploaded.name}: {exc}")
            progress.progress((idx+1)/len(uploads), text=f"Okunuyor: {uploaded.name}")
        combined = pd.concat([x for x in frames if x is not None and not x.empty], ignore_index=True) if any(x is not None and not x.empty for x in frames) else pd.DataFrame()
        excluded_combined = pd.concat(excluded_frames, ignore_index=True) if excluded_frames else pd.DataFrame()
        if not combined.empty:
            # Ensure month/cycle fields exist and use statement month for statement-based comparison.
            if "Ekstre Ayı" not in combined: combined["Ekstre Ayı"] = statement_month_fallback
            combined["Ekstre Ayı"] = combined["Ekstre Ayı"].fillna(statement_month_fallback).astype(str)
            combined["Dahil"] = combined["Dahil"].fillna(True).astype(bool)
            st.session_state["import_preview"] = combined
            st.session_state["import_excluded"] = excluded_combined
            st.session_state["import_source_name"] = ", ".join([x.name for x in uploads])
        for err in parse_errors: st.error(err)
        if combined.empty and not parse_errors: st.warning("İşlem satırı bulunamadı.")
    preview = st.session_state.get("import_preview")
    if preview is not None and not preview.empty:
        render_category_summary(preview, "Yüklenen ekstrelerin önizleme özeti", "Önizlemede sınıflandırılacak işlem bulunamadı.")
        st.markdown("### İşlem satırlarını kontrol et")
        st.caption(f"{len(preview)} işlem hazır. 'Ekstre Ayı' karşılaştırma dönemidir; taksitli işlemlerde görünen asıl işlem tarihi daha eski olabilir.")
        columns = ["Ekstre Ayı", "İşlem Tarihi", "Açıklama", "Tutar (TL)", "Ana Kategori", "İşletme", "Alt Kategori", "Harcama Sahibi", "Kart", "İşlem Türü", "Tutar Güveni", "Kontrol", "Dahil", "sourceRowId", "Dosya"]
        edit_cols = [c for c in columns if c in preview.columns]
        editable = st.data_editor(
            preview[edit_cols], width="stretch", num_rows="dynamic", height=450, key="import_editor",
            column_config={
                "Ana Kategori": st.column_config.SelectboxColumn("Ana Kategori", options=CATEGORIES, required=True),
                "Harcama Sahibi": st.column_config.SelectboxColumn("Harcama Sahibi", options=OWNERS, required=True),
                "İşlem Türü": st.column_config.SelectboxColumn("İşlem Türü", options=["purchase","installment","refund","fee"], required=True),
                "Dahil": st.column_config.CheckboxColumn("Dahil", help="İşaretliyse Firebase'e kaydedilir."),
                "Tutar (TL)": st.column_config.NumberColumn("Tutar (TL)", format="%.2f", min_value=-10000000.0, max_value=10000000.0),
            },
        )
        a, b = st.columns([1,1])
        with a:
            if st.button("✨ Yapay zekâyla kategorileri düzelt", disabled=(not bool(AI.get("api_key")) or month_closed), width="stretch"):
                try:
                    with st.spinner("İşletme ve kategoriler sınıflandırılıyor..."):
                        st.session_state["import_preview"] = ai_classify_dataframe(editable.copy())
                    st.success("Sınıflandırma bitti. Sonuçları tekrar kontrol et.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Sınıflandırma başarısız: {exc}")
        with b:
            if st.button("💾 Onaylanan işlemleri Firebase'e kaydet", type="primary", width="stretch", disabled=month_closed):
                saveable = editable[editable["Dahil"].astype(bool)].copy()
                saved, duplicates, skipped = 0, 0, 0
                try:
                    existing = load_transactions(uid, limit=1000)
                    existing_keys = {x.get("dedupeKey") for x in existing}
                    closed_statements = safe_load_collection(uid, "statements")
                    closed_keys = {(str(s.get("month", "")), str(s.get("card", ""))) for s in closed_statements if s.get("closed") or s.get("status") in ["Kesildi", "Ödendi"]}
                    months_to_check = sorted({str(x)[:7] for x in saveable.get("Ekstre Ayı", pd.Series([statement_month_fallback])).dropna().astype(str)})
                    month_closure_map = {m: get_month_closure(uid, m) for m in months_to_check}
                    closed_month_keys = {m for m, meta in month_closure_map.items() if meta.get("closed")}
                    progress = st.progress(0, text="Kayıtlar Firebase'e aktarılıyor...")
                    locked_rows = 0
                    for idx, (_, r) in enumerate(saveable.iterrows()):
                        dt = parse_date(r.get("İşlem Tarihi"))
                        amount = parse_amount_generic(r.get("Tutar (TL)"))
                        desc = str(r.get("Açıklama", "")).strip()
                        statement_month = str(r.get("Ekstre Ayı", statement_month_fallback))[:7]
                        if not dt or amount is None or not desc:
                            skipped += 1
                            continue
                        category = str(r.get("Ana Kategori", "Diğer"))
                        if category not in CATEGORIES: category = "Diğer"
                        owner = str(r.get("Harcama Sahibi", "Belirsiz"))
                        if owner not in OWNERS: owner = "Belirsiz"
                        row_card = str(r.get("Kart", card_name))[:100]
                        if statement_month in closed_month_keys or (statement_month, row_card) in closed_keys:
                            locked_rows += 1
                            continue
                        row = {
                            "date": dt, "calendarMonth": dt[:7], "month": statement_month, "statementMonth": statement_month,
                            "amount": float(amount), "description": desc, "category": category,
                            "merchant": str(r.get("İşletme", ""))[:100] or clean_merchant(desc),
                            "subcategory": str(r.get("Alt Kategori", ""))[:100], "owner": owner,
                            "card": row_card, "transactionType": str(r.get("İşlem Türü", "purchase")),
                            "sourceRowId": str(r.get("sourceRowId", "")), "sourceFile": str(r.get("Dosya", st.session_state.get("import_source_name", "upload"))),
                            "reviewNotes": str(r.get("Kontrol", "")), "amountConfidence": str(r.get("Tutar Güveni", "")),
                        }
                        row["dedupeKey"] = stable_dedupe_key(row)
                        if row["dedupeKey"] in existing_keys:
                            duplicates += 1
                        else:
                            create_document("transactions", {**row, "ownerUid": uid, "createdAt": datetime.utcnow().isoformat(timespec="seconds")})
                            existing_keys.add(row["dedupeKey"])
                            saved += 1
                        progress.progress((idx+1)/max(1,len(saveable)), text=f"Kaydediliyor: {idx+1}/{len(saveable)}")
                    st.success(f"Aktarım tamamlandı: {saved} yeni işlem, {duplicates} mükerrer atlandı, {skipped} eksik satır atlandı.")
                    if locked_rows:
                        st.warning(f"{locked_rows} işlem kaydedilmedi; ilgili ay veya kart ekstresi kapalı. Ekstre İçe Aktar bölümünden ayı, gerekirse Kartlar ve Ekstreler bölümünden kart ekstresini yeniden açıp aktarımı tekrarla.")
                    st.session_state.pop("import_preview", None)
                    load_transactions.clear()
                    st.rerun()
                except Exception as exc:
                    st.error(f"Aktarım durdu: {exc}. Bir kısmı kaydedilmiş olabilir; aynı dosyayı tekrar yüklersen sourceRowId ile mükerrer kontrolü yapılır.")
        excluded_df = st.session_state.get("import_excluded")
        if excluded_df is not None and not excluded_df.empty:
            with st.expander(f"Otomatik hariç bırakılan satırlar ({len(excluded_df)})", expanded=False):
                st.dataframe(excluded_df, hide_index=True, width="stretch")
                st.download_button("Hariç tutulan satırları indir", excluded_df.to_csv(index=False).encode("utf-8-sig"), "ekstre_haric_satirlar.csv", "text/csv")

elif page == "💳 Kartlar ve Ekstreler":
    title_hero(month_label, "Kartları kişiye göre ayır, ekstreyi tek dokunuşla kapat ve dönem toplamını sabitle.")
    if month_closed:
        st.info("Bu ay genel olarak kapatılmış. Kart ekstrelerinde değişiklik yapmak için Ekstre İçe Aktar bölümünden önce ayı yeniden aç.")
    cards = safe_load_collection(uid, "cards")
    statements = safe_load_collection(uid, "statements")
    existing_statement_map = {(str(s.get("month", "")), str(s.get("card", ""))): s for s in statements}
    left, right = st.columns([0.9, 1.1], gap="large")
    with left:
        section("💳", "Kartlar", "Senin, eşinin ve diğer hesapların ayrı ayrı")
        with st.form("new_card_form"):
            card_label = st.text_input("Kart / hesap adı", placeholder="Örn. Benim Axess, Eşimin Akbank")
            bank = st.text_input("Banka", placeholder="Örn. Akbank")
            card_owner = st.selectbox("Kart sahibi", ["Belirsiz", "Ben", "Eşim", "Ortak", "Diğer"])
            cutoff_day = st.number_input("Ekstre kesim günü", min_value=1, max_value=31, value=7)
            due_day = st.number_input("Son ödeme günü", min_value=1, max_value=31, value=17)
            save_card = st.form_submit_button("➕ Kartı ekle", type="primary", width="stretch")
        if save_card:
            if not card_label.strip():
                st.error("Kart / hesap adı gerekli.")
            else:
                slug = re.sub(r"[^a-zA-Z0-9]+", "-", card_label.strip()).strip("-").lower()
                doc_id = f"{uid}_{slug}"
                try:
                    write_document("cards", doc_id, {"ownerUid":uid,"name":card_label.strip(),"bank":bank.strip(),"owner":card_owner,"cutoffDay":int(cutoff_day),"dueDay":int(due_day),"updatedAt":datetime.utcnow().isoformat(timespec="seconds")})
                    st.success("Kart kaydedildi.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Kart kaydedilemedi: {exc}")
        if cards:
            cdf = pd.DataFrame([{"Kart / hesap":c.get("name"),"Banka":c.get("bank"),"Sahibi":c.get("owner"),"Kesim günü":c.get("cutoffDay"),"Son ödeme günü":c.get("dueDay")} for c in cards])
            st.dataframe(cdf, hide_index=True, width="stretch")
            with st.expander("Kart sahibi ve tarihlerini düzenle", expanded=False):
                for card_item in cards:
                    card_id = card_item.get("id")
                    with st.form(f"edit_card_{card_id}"):
                        st.markdown(f"**{card_item.get('name', 'Kart')}**")
                        e1, e2, e3 = st.columns(3)
                        with e1:
                            edit_owner = st.selectbox("Kart sahibi", ["Belirsiz", "Ben", "Eşim", "Ortak", "Diğer"], index=( ["Belirsiz", "Ben", "Eşim", "Ortak", "Diğer"].index(card_item.get("owner", "Belirsiz")) if card_item.get("owner", "Belirsiz") in ["Belirsiz", "Ben", "Eşim", "Ortak", "Diğer"] else 0), key=f"edit_owner_{card_id}")
                        with e2:
                            edit_cutoff = st.number_input("Kesim günü", min_value=1, max_value=31, value=int(card_item.get("cutoffDay", 7)), key=f"edit_cutoff_{card_id}")
                        with e3:
                            edit_due = st.number_input("Son ödeme günü", min_value=1, max_value=31, value=int(card_item.get("dueDay", 17)), key=f"edit_due_{card_id}")
                        if st.form_submit_button("Kart bilgilerini kaydet", width="stretch"):
                            try:
                                write_document("cards", card_id, {"ownerUid":uid,"name":card_item.get("name", "Kart"),"bank":card_item.get("bank", ""),"owner":edit_owner,"cutoffDay":int(edit_cutoff),"dueDay":int(edit_due),"updatedAt":datetime.utcnow().isoformat(timespec="seconds")})
                                st.success("Kart bilgileri güncellendi.")
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Kart bilgileri kaydedilemedi: {exc}")
        else:
            st.info("Önce kendi ve eşinin kartlarını ayrı isimlerle ekle. Ekstre içe aktarırken burada tanımlı kartı seçebilirsin.")

    with right:
        section("🔒", "Ekstreyi kapat", f"Seçili dönem: {month_label}")
        st.caption("Kapatma işlemi ilgili kartın seçili ayını sabitler. Sonradan içe aktarılan işlemler, ekstre yeniden açılmadıkça kaydedilmez.")
        if not cards:
            st.warning("Ekstre kapatma düğmesi için önce en az bir kart tanımla.")
        else:
            for card_item in cards:
                name = str(card_item.get("name", "Kart"))
                owner_text = str(card_item.get("owner", "Belirsiz"))
                current_statement = existing_statement_map.get((selected_month, name))
                txs_for_card = [x for x in load_transactions(uid, selected_month) if str(x.get("card", "")) == name]
                # Card payments are transfers against the card balance, not merchant spend.
                eligible = [x for x in txs_for_card if str(x.get("transactionType", "purchase")).lower() not in ["payment", "card_payment", "kart ödemesi"]]
                computed_total = sum(float(x.get("amount", 0) or 0) for x in eligible)
                with st.container(border=True):
                    c1, c2 = st.columns([1.7, 1])
                    with c1:
                        st.markdown(f"**💳 {name}**")
                        st.caption(f"Kart sahibi: {owner_text} · {len(eligible)} işlem · Toplam: {money(computed_total)}")
                        if current_statement and (current_statement.get("closed") or current_statement.get("status") in ["Kesildi", "Ödendi"]):
                            st.success(f"🔒 Ekstre kapalı · {money(current_statement.get('total', computed_total))}")
                        else:
                            st.info("🟢 Ekstre açık")
                    with c2:
                        if current_statement and (current_statement.get("closed") or current_statement.get("status") in ["Kesildi", "Ödendi"]):
                            if st.button("🔓 Ekstreyi yeniden aç", key=f"reopen_{selected_month}_{name}", width="stretch", disabled=month_closed):
                                try:
                                    sid = current_statement.get("id") or f"{uid}_{selected_month}_{re.sub(r'[^a-zA-Z0-9]+','-',name).strip('-').lower()}"
                                    write_document("statements", sid, {"ownerUid":uid,"month":selected_month,"card":name,"cardOwner":owner_text,"status":"Açık","closed":False,"updatedAt":datetime.utcnow().isoformat(timespec="seconds")})
                                    st.success("Ekstre yeniden açıldı.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Ekstre açılamadı: {exc}")
                        else:
                            if st.button("🔒 Ekstreyi kapat", key=f"close_{selected_month}_{name}", type="primary", width="stretch", disabled=month_closed):
                                slug = re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower()
                                sid = f"{uid}_{selected_month}_{slug}"
                                cutoff, due = scheduled_statement_dates(selected_month, card_item.get("cutoffDay", 7), card_item.get("dueDay", 17))
                                try:
                                    write_document("statements", sid, {
                                        "ownerUid":uid,"month":selected_month,"card":name,"cardOwner":owner_text,
                                        "cutoffDate":cutoff.isoformat(),"dueDate":due.isoformat(),
                                        "total":round(computed_total, 2),"transactionCount":len(eligible),
                                        "status":"Kesildi","closed":True,
                                        "closedAt":datetime.utcnow().isoformat(timespec="seconds"),
                                        "updatedAt":datetime.utcnow().isoformat(timespec="seconds"),
                                    })
                                    st.success(f"{name} ekstresi {money(computed_total)} olarak kapatıldı.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Ekstre kapatılamadı: {exc}")
    st.markdown("---")
    section("🗂️", "Ekstre geçmişi", "Kart ve kişiye göre kapatılmış dönemler")
    statements = safe_load_collection(uid, "statements")
    if statements:
        sdf = pd.DataFrame([{"Ay":month_label_tr(s.get("month", "")),"Dönem kodu":s.get("month"),"Kart":s.get("card"),"Sahibi":s.get("cardOwner", "Belirsiz"),"Kesim tarihi":s.get("cutoffDate"),"Son ödeme":s.get("dueDate"),"Ekstre (TL)":s.get("total"),"İşlem sayısı":s.get("transactionCount", 0),"Durum":s.get("status")} for s in statements])
        sdf = sdf.sort_values(["Dönem kodu","Kart"], ascending=[False,True])
        st.dataframe(sdf.drop(columns=["Dönem kodu"]), hide_index=True, width="stretch")
    else:
        st.info("Henüz kapatılmış ekstre yok. Her kart için ilgili ayda 'Ekstreyi kapat' düğmesini kullanabilirsin.")

elif page == "🔎 Harcama Analizi":
    title_hero("Harcama keşfi", "Bir kategori seç; işletme, kişi ve işlem düzeyinde ayrıntıya in.")
    all_rows = load_transactions(uid, limit=1000)
    if not all_rows:
        st.info("Analiz için önce ekstre yükle veya harcama kaydı ekle.")
    else:
        df = pd.DataFrame(all_rows)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        months = sorted(df["month"].dropna().astype(str).unique()) if "month" in df else []
        default_start = months[max(0,len(months)-3)] if months else selected_month
        filters = st.columns(4)
        with filters[0]: start_month = st.selectbox("Başlangıç ayı", months or [selected_month], index=(months.index(default_start) if default_start in months else 0))
        with filters[1]: end_month = st.selectbox("Bitiş ayı", months or [selected_month], index=(months.index(months[-1]) if months else 0))
        with filters[2]: cat_options = ["Tümü"] + sorted(df["category"].dropna().astype(str).unique().tolist())
        category_filter = st.selectbox("Ana kategori", cat_options)
        with filters[3]: owner_filter = st.selectbox("Harcama sahibi", ["Tümü"] + OWNERS)
        dff = df[(df["month"].astype(str) >= start_month) & (df["month"].astype(str) <= end_month)].copy()
        if category_filter != "Tümü": dff = dff[dff["category"] == category_filter]
        if owner_filter != "Tümü" and "owner" in dff: dff = dff[dff["owner"] == owner_filter]
        merchants = sorted(dff.get("merchant", pd.Series(dtype=str)).dropna().astype(str).unique().tolist())
        selected_merchant = st.selectbox("İşletme / alt kırılım", ["Tümü"] + merchants)
        if selected_merchant != "Tümü": dff = dff[dff["merchant"] == selected_merchant]
        c1,c2,c3 = st.columns(3)
        c1.metric("Filtredeki net tutar", money(dff["amount"].sum() if not dff.empty else 0))
        c2.metric("İşlem sayısı", f"{len(dff):,}".replace(",","."))
        c3.metric("İşletme sayısı", str(dff["merchant"].nunique() if not dff.empty and "merchant" in dff else 0))
        left,right = st.columns([1,1], gap="large")
        with left:
            section("🏪", "İşletme bazında", "A101, BİM, Migros ve diğer işletmeler ayrı ayrı")
            if not dff.empty and "merchant" in dff:
                md = dff.groupby("merchant", as_index=False)["amount"].sum().sort_values("amount", ascending=False).head(15)
                md = md.copy()
                md["Tutar etiketi"] = md["amount"].map(money)
                fig = px.bar(md, x="amount", y="merchant", text="Tutar etiketi", orientation="h", template="plotly_dark", color="amount", color_continuous_scale=["#6388d2","#43bda6"])
                fig.update_traces(textposition="outside", textfont=dict(color="#ffffff", size=10), cliponaxis=False)
                xmax = float(md["amount"].max()) if not md.empty else 0
                fig.update_layout(height=380, margin=dict(l=0,r=95,t=5,b=5), coloraxis_showscale=False, xaxis_title="TL", yaxis_title="", yaxis={"categoryorder":"total ascending"}, xaxis=dict(range=[min(0,float(md["amount"].min())), xmax*1.4 if xmax else 1]), font=dict(color="#edf4ff",size=10))
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        with right:
            section("📈", "Aylık hareket", "Seçili aralıkta kategori / işletme eğilimi")
            if not dff.empty:
                group_field = "merchant" if selected_merchant == "Tümü" and category_filter != "Tümü" else "category"
                tr = dff.groupby(["month", group_field], as_index=False)["amount"].sum()
                tr["Tutar etiketi"] = tr["amount"].map(money)
                fig = px.line(tr, x="month", y="amount", color=group_field, markers=True, text="Tutar etiketi", template="plotly_dark")
                fig.update_traces(textposition="top center", textfont=dict(color="#ffffff", size=9), cliponaxis=False)
                fig.update_layout(height=380, margin=dict(l=0,r=10,t=24,b=5), xaxis_title="Ekstre ayı", yaxis_title="TL", legend_title_text="", font=dict(color="#edf4ff",size=10))
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        section("🔍", "İşlem detayları", "Kategori filtresinin altındaki tüm işlemler")
        st.dataframe(dff[[c for c in ["month","date","description","category","merchant","subcategory","amount","owner","card","transactionType"] if c in dff.columns]].sort_values(["month","date"], ascending=[False,False]), hide_index=True, width="stretch", height=420)
        st.download_button("⬇️ Filtrelenmiş işlemleri indir", dff.to_csv(index=False).encode("utf-8-sig"), "harcama_analizi.csv", "text/csv")

elif page == "📊 Ay Karşılaştırma":
    title_hero("Ay karşılaştırma", "Önceki aya göre hangi kategori ve işletmenin ne kadar değiştiğini görün.")
    all_rows = load_transactions(uid, limit=1000)
    if not all_rows:
        st.info("Karşılaştırma için ekstre verileri gerekiyor.")
    else:
        df = pd.DataFrame(all_rows)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        months = sorted(df["month"].dropna().astype(str).unique())
        if len(months) < 2:
            st.info("Ay karşılaştırması için en az iki farklı ekstre ayı gerekli.")
        else:
            c1,c2 = st.columns(2)
            with c1: previous = st.selectbox("Karşılaştırma ayı", months, index=max(0,len(months)-2), format_func=month_label_tr)
            with c2: current = st.selectbox("Güncel ay", months, index=len(months)-1, format_func=month_label_tr)
            view_type = st.segmented_control("Karşılaştırma düzeyi", ["Ana kategori", "İşletme"], default="Ana kategori")
            group = "category" if view_type == "Ana kategori" else "merchant"
            p = df[df["month"] == previous].groupby(group)["amount"].sum()
            c = df[df["month"] == current].groupby(group)["amount"].sum()
            compare = pd.concat([p.rename("Önceki ay"), c.rename("Seçili ay")], axis=1).fillna(0)
            compare["Fark (TL)"] = compare["Seçili ay"] - compare["Önceki ay"]
            compare["Değişim (%)"] = compare.apply(lambda r: ((r["Fark (TL)"] / abs(r["Önceki ay"])) * 100) if r["Önceki ay"] else (100.0 if r["Seçili ay"] else 0.0), axis=1)
            compare = compare.sort_values("Fark (TL)", ascending=False)
            st.dataframe(compare.reset_index(names="Kategori / işletme").style.format({"Önceki ay": "{:,.2f}", "Seçili ay": "{:,.2f}", "Fark (TL)": "{:,.2f}", "Değişim (%)": "{:+.1f}%"}), hide_index=True, width="stretch")
            compare_plot = compare.reset_index(names="Kalem").head(15).copy()
            compare_plot["Fark etiketi"] = compare_plot["Fark (TL)"].map(money)
            fig = px.bar(compare_plot, x="Kalem", y="Fark (TL)", text="Fark etiketi", color="Fark (TL)", color_continuous_scale=["#6388d2","#43bda6"], template="plotly_dark")
            fig.update_traces(textposition="outside", textfont=dict(color="#ffffff", size=10), cliponaxis=False)
            ymin = float(compare_plot["Fark (TL)"].min()) if not compare_plot.empty else 0
            ymax = float(compare_plot["Fark (TL)"].max()) if not compare_plot.empty else 0
            pad = max(abs(ymin), abs(ymax), 1) * .28
            fig.update_layout(height=380, margin=dict(l=0,r=12,t=26,b=5), coloraxis_showscale=False, xaxis_title="", yaxis_title="Fark (TL)", font=dict(color="#edf4ff",size=10), yaxis=dict(range=[ymin-pad, ymax+pad]))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            st.caption("Karşılaştırmalar ekstre ayına göre yapılır. Taksitler, harcamanın özgün tarihi eski olsa bile içinde bulunduğu ekstre dönemine göre raporlanır.")

elif page == "⚙️ Veri Yönetimi":
    title_hero("Veri yönetimi", "Verilerini dışa aktar ve geçmiş ayların yedeğini al.")
    st.info("Finansal işlem verileri GitHub koduna yazılmaz; Firebase Firestore'da oturum açan kullanıcıya ait olarak tutulur.")
    if st.button("📦 Tüm kayıtları hazırla", type="primary"):
        try:
            txs = load_transactions(uid, limit=1000)
            budgets = safe_load_collection(uid, "monthly_budgets")
            cards = safe_load_collection(uid, "cards")
            statements = safe_load_collection(uid, "statements")
            st.session_state["backup_tx"] = txs
            st.session_state["backup_budgets"] = budgets
            st.session_state["backup_cards"] = cards
            st.session_state["backup_statements"] = statements
            st.success("Dışa aktarılacak kayıtlar hazır.")
        except Exception as exc:
            st.error(f"Kayıtlar alınamadı: {exc}")
    if "backup_tx" in st.session_state:
        txs = st.session_state["backup_tx"]
        budgets = st.session_state["backup_budgets"]
        cards = st.session_state["backup_cards"]
        statements = st.session_state["backup_statements"]
        txdf = pd.DataFrame(txs)
        if not txdf.empty:
            st.download_button("Harcamalar CSV", txdf.to_csv(index=False).encode("utf-8-sig"), "tum_harcamalar.csv", "text/csv")
        xls = BytesIO()
        with pd.ExcelWriter(xls, engine="openpyxl") as writer:
            pd.DataFrame(txs).to_excel(writer, sheet_name="Harcamalar", index=False)
            pd.DataFrame(budgets).to_excel(writer, sheet_name="AylikButce", index=False)
            pd.DataFrame(cards).to_excel(writer, sheet_name="Kartlar", index=False)
            pd.DataFrame(statements).to_excel(writer, sheet_name="Ekstreler", index=False)
        st.download_button("📥 Tüm kayıtları Excel indir", xls.getvalue(), "aile_butce_yedek.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.caption("Firebase Spark ücretsiz planında otomatik veritabanı yedeği açık olmayabilir. Bu dışa aktarımı düzenli almanı öneririz.")

st.divider()
st.caption("Aile Bütçe Merkezi · Güvenli oturum · Geçmişe dönük veriler ayrı ekstre aylarıyla saklanır.")
