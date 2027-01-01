"""Aile Bütçe — tek sayfalık aylık bütçe takibi (Streamlit + Firestore)."""
import calendar
import html
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests
import streamlit as st

import maas

st.set_page_config(page_title="Aile Bütçe", page_icon="💠", layout="centered")

# Renkler .streamlit/config.toml dosyasındadır; burada yalnızca yerleşim var.
st.markdown("""
<style>
.block-container{max-width:560px;padding:4.5rem 1rem 3rem}
.st-key-ay [data-baseweb="select"]>div{font-weight:600;font-size:1.05rem}
.ozet{background:#1d4d44;margin-bottom:1rem;color:#f3f8f5;border-radius:1.25rem;padding:1.35rem 1.35rem 1.2rem}
.ozet .etiket{font-size:.95rem;color:#bfd6cd}
.ozet .tutar{font-size:clamp(2.5rem,11.5vw,3.3rem);font-weight:700;line-height:1.15;letter-spacing:-.03em;font-variant-numeric:tabular-nums;color:#fff}
.ozet .tutar.eksi{color:#ffc2b0}
.ozet .kart{margin-top:.9rem;padding:.6rem .8rem;border-radius:.75rem;background:#2b6155;font-size:.95rem}
.ozet .kart.es{background:#f2c879;color:#3d2c08}
.cubuk{height:.6rem;border-radius:1rem;background:#8fd0a8;overflow:hidden;margin:1.2rem 0 .7rem}
.cubuk i{display:block;height:100%;background:#f0a583}
.toplam{display:flex;justify-content:space-between;gap:.5rem}
.toplam div{font-size:.85rem}
.toplam span{color:#bfd6cd}
.toplam .odeme span{color:#f7bfa5}
.toplam .kalan span{color:#a5e0bb}
.toplam b{display:block;font-size:1.05rem;font-variant-numeric:tabular-nums;white-space:nowrap}
.st-key-kutu_expenses,.st-key-kutu_income{border-radius:1.25rem;padding:1rem .6rem .6rem;gap:.5rem}
.st-key-kutu_expenses{background:#f8ebe2}
.st-key-kutu_income{background:#dfeee3}
.baslik{display:flex;justify-content:space-between;font-weight:700;font-size:1.1rem;padding:0 .75rem 1rem}
.baslik.expenses span:last-child{color:#9a4520}
.baslik.income span:last-child{color:#1f6b41}
[class*="st-key-liste_"]{gap:.3rem}
[class*="st-key-liste_"] button{min-height:3.1rem;border:0;background:#fffdfa}
[class*="st-key-liste_"] button:hover{background:#fff;box-shadow:0 0 0 2px rgba(29,77,68,.35)}
[class*="st-key-liste_"] button>div,[class*="st-key-liste_"] button>div>span,[class*="st-key-liste_"] button [data-testid="stMarkdownContainer"]{width:100%}
[class*="st-key-liste_"] button p{display:flex;align-items:center;gap:.7rem;width:100%;text-align:left}
[class*="st-key-liste_"] button strong{margin-left:auto;white-space:nowrap;font-variant-numeric:tabular-nums}
</style>
""", unsafe_allow_html=True)

COLLECTIONS = {"monthly_budgets", "transactions", "statements", "app_meta"}
UID = "public-family-budget"  # Mevcut kayıtlar bu kimlikle saklanıyor; değiştirmeyin.
MONTHS = [f"{y}-{m:02d}" for y in range(2026, 2031) for m in range(1, 13) if (y, m) >= (2026, 10)]
INCOME_ORDER = ["Sizin Maaş", "Eş Maaş", "Sizin Ek Ders", "Eş Ek Ders"]
EXPENSE_ORDER = ["Akbank Kredi Kartı F", "Akbank A", "Ziraat A", "İşbank F", "Eminevim", "Colendi"]
ICONS = {
    "Akbank Kredi Kartı F": ":blue[:material/credit_card:]", "Akbank A": ":violet[:material/credit_card:]",
    "Ziraat A": ":violet[:material/credit_card:]", "İşbank F": ":blue[:material/credit_card:]",
    "Eminevim": ":orange[:material/home:]", "Colendi": ":orange[:material/account_balance:]",
    "Sizin Maaş": ":green[:material/payments:]", "Eş Maaş": ":green[:material/payments:]",
    "Sizin Ek Ders": ":green[:material/school:]", "Eş Ek Ders": ":green[:material/school:]",
}
DEFAULT_ICONS = {"expenses": ":gray[:material/receipt_long:]", "income": ":green[:material/add_card:]"}
EK_DERS_HOURS = {"Sizin Ek Ders": ("myHours", 76.0), "Eş Ek Ders": ("spouseHours", 0.0)}
# Uygulamanın hesapladığı gelirler: kalem -> (kişi, hesaptaki alan)
AUTO_INCOME = {
    "Sizin Maaş": ("ben", "maas"), "Eş Maaş": ("es", "maas"),
    "Sizin Ek Ders": ("ben", "ek_ders"), "Eş Ek Ders": ("es", "ek_ders"),
}
# Kayıttaki adlar değişmeden ekranda gösterilen adlar.
DISPLAY_NAMES = {
    "Sizin Maaş": "Senin maaşın", "Eş Maaş": "Eşinin maaşı",
    "Sizin Ek Ders": "Senin ek dersin", "Eş Ek Ders": "Eşinin ek dersi",
}
# Eski başlangıç tutarları: kayıtta bunlar duruyorsa elle girilmemiş demektir.
OLD_DEFAULT_INCOME = {
    "Sizin Maaş": {73800, 74596}, "Eş Maaş": {73200}, "Sizin Ek Ders": {19800, 16722.28}, "Eş Ek Ders": {20800},
}
LEGACY_EXPENSE_NAMES = {
    "Sizin Akbank": "Akbank Kredi Kartı F", "Eş Akbank": "Akbank A",
    "İş Bankası": "İşbank F", "Ziraat": "Ziraat A",
}

try:
    PROJECT_ID = str(st.secrets["firebase"]["project_id"]).strip()
except Exception:
    PROJECT_ID = ""
FS_DOC_ROOT = f"projects/{PROJECT_ID}/databases/(default)/documents"
FS_ROOT = f"https://firestore.googleapis.com/v1/{FS_DOC_ROOT}"


# ---------- Tarih, tutar ve harcama dönemi hesapları ----------
CUTOFF_DAYS = {"es": 30, "kendi": 7}  # Olağan kesim günleri; farklı aylar uygulamadan elle girilir.
AYLAR_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def money(value):
    try:
        amount = float(value)
        # Whole-lira amounts stay compact (54.000 TL); preserve kuruş when present.
        formatted = f"{amount:,.0f}" if amount.is_integer() else f"{amount:,.2f}"
        return f"{formatted} TL".replace(",", "X").replace(".", ",").replace("X", ".")
    except (ValueError, TypeError):
        return "0 TL"


def today_tr():
    return datetime.now(ZoneInfo("Europe/Istanbul")).date()


def month_label_tr(month_key):
    try:
        year, month = map(int, str(month_key)[:7].split("-"))
        return f"{AYLAR_TR[month - 1]} {year}"
    except Exception:
        return str(month_key)


def day_label_tr(day):
    return f"{day.day} {AYLAR_TR[day.month - 1]}"


def with_suffix(month, kind):
    """Ay adını ekiyle yazar: Ocak'ta, Ocak'a, Ocak'ın."""
    suffixes = {
        "de": ["ta", "ta", "ta", "da", "ta", "da", "da", "ta", "de", "de", "da", "ta"],
        "e": ["a", "a", "a", "a", "a", "a", "a", "a", "e", "e", "a", "a"],
        "in": ["ın", "ın", "ın", "ın", "ın", "ın", "un", "un", "ün", "in", "ın", "ın"],
    }
    return f"{AYLAR_TR[month - 1]}'{suffixes[kind][month - 1]}"


def until(day):
    return f"{day.day} {with_suffix(day.month, 'e')} kadar"


def add_months(year, month, delta=1):
    n = year * 12 + (month - 1) + delta
    return n // 12, n % 12 + 1


def cutoff_date(card, year, month, cutoffs=None):
    """Kartın o ayki kesim günü: elle girilmişse o tarih, yoksa olağan gün."""
    manual = ((cutoffs or {}).get(card) or {}).get(f"{year}-{month:02d}")
    if manual:
        try:
            return date.fromisoformat(str(manual))
        except ValueError:
            pass
    return date(year, month, min(CUTOFF_DAYS[card], calendar.monthrange(year, month)[1]))


def editable_cutoff_month(card, today, cutoffs=None):
    """Sıradaki kesimin ayı; yeni geçmiş bir kesim birkaç gün daha düzeltilebilir."""
    for delta in range(-1, 3):
        year, month = add_months(today.year, today.month, delta)
        latest = max(cutoff_date(card, year, month), cutoff_date(card, year, month, cutoffs))
        if latest + timedelta(days=5) >= today:
            break
    return year, month


def spending_cycle_window(month_key, cutoffs=None):
    """Return (cycle_start, cycle_end) for the spending period of `month_key`.

    `cycle_end` is the spouse card's cutoff for the preceding month: the 30th
    (or last day of February) unless a date was entered by hand.
    """
    year, month = map(int, str(month_key)[:7].split("-"))
    cycle_start = cutoff_date("es", *add_months(year, month, -2), cutoffs) + timedelta(days=1)
    cycle_end = cutoff_date("es", *add_months(year, month, -1), cutoffs)
    return cycle_start, cycle_end


def daily_spending_summary(month_key, net_cash, total_income, today=None, cutoffs=None):
    """Compute daily spending allowance: visible Planlanan kalan / remaining days
    until the statement's last day before rolling into the next month.
    """
    today = today or today_tr()
    cycle_start, cycle_end = spending_cycle_window(month_key, cutoffs)
    if today > cycle_end:
        active_month_key, _, _ = active_spending_status(today, cutoffs)
        cycle_start, cycle_end = spending_cycle_window(active_month_key, cutoffs)

    total_days = (cycle_end - cycle_start).days + 1
    end_label = f"{cycle_end.day} {AYLAR_TR[cycle_end.month - 1]}"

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


def parse_amount(text):
    """54000, 54.000 ve 54.000,50 yazımlarını sayıya çevirir."""
    raw = re.sub(r"(?i)tl|₺|\s", "", str(text or ""))
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d{1,2})?|\d+,\d{1,2}", raw):
        raw = raw.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{1,2})?", raw):
        raw = raw.replace(",", "")
    if not re.fullmatch(r"\d+(\.\d{1,2})?", raw):
        raise ValueError("Tutarı 54000, 54.000 veya 54.000,50 biçiminde yaz.")
    return float(raw)


def active_spending_status(today, cutoffs=None):
    """Bugün hangi ayın maaşı harcanıyor, hangi kart kullanılmalı?"""
    for delta in range(-1, 3):
        cut_year, cut_month = add_months(today.year, today.month, delta)
        cycle_end = cutoff_date("es", cut_year, cut_month, cutoffs)
        if cycle_end >= today:
            break
    year, month = add_months(cut_year, cut_month, 1)
    own_cutoff = cutoff_date("kendi", cut_year, cut_month, cutoffs)
    use_wife_card = today <= own_cutoff
    if use_wife_card:
        text = f"💳 <b>Eşinin kartını kullan</b><br>{until(own_cutoff)}"
    else:
        text = f"💳 <b>Kendi kartını kullan</b><br>{until(cycle_end)}"
    return f"{year}-{month:02d}", text, use_wife_card


# ---------- Firestore ----------
def fs_request(method, url, **kwargs):
    response = requests.request(method, url, timeout=30, **kwargs)
    if response.status_code >= 400:
        try:
            detail = response.json()["error"]["message"]
        except Exception:
            detail = response.text
        raise RuntimeError(f"Firestore isteği başarısız ({response.status_code}): {detail}")
    return response.json() if response.text else None


@st.cache_data(ttl=60, show_spinner=False)
def get_document(collection, doc_id):
    if collection not in COLLECTIONS:
        raise ValueError("İzin verilmeyen koleksiyon.")
    response = requests.get(f"{FS_ROOT}/{collection}/{doc_id}", timeout=20)
    if response.status_code == 404:
        return None
    if response.status_code == 403:
        # Kurallar, olmayan belge için de 403 döndürebilir; listeden kontrol et.
        rows = list_documents(collection, UID)
        return next((row for row in rows if row["id"] == doc_id), None)
    if response.status_code >= 400:
        raise RuntimeError(f"Firestore belge okuma hatası ({response.status_code}): {response.text[:300]}")
    doc = response.json()
    return {**from_fs_fields(doc.get("fields", {})), "id": doc["name"].rsplit("/", 1)[-1]}


def clear_firestore_caches():
    for cached in (get_document, list_documents, get_budget, load_transactions,
                   get_month_closure):
        cached.clear()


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
    return rows[0] if rows else None


def save_budget(uid, month_key, data):
    closure = get_month_closure(uid, month_key)
    if closure.get("closed"):
        raise RuntimeError(f"{month_label_tr(month_key)} ayı kapalı. Değişiklik için önce ayı yeniden aç.")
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
    if "incomeMode" in data:
        payload["incomeMode"] = data["incomeMode"]
    if "grossIncome" in data:
        payload["grossIncome"] = data["grossIncome"]
    doc_id = budget_id(uid, month_key)
    # Upsert the deterministic monthly document. A first-time save must CREATE it;
    # PATCH against a missing document can fail or leave default values in use.
    existing_document = get_document("monthly_budgets", doc_id)
    if existing_document:
        saved_document = write_document("monthly_budgets", doc_id, payload)
    else:
        saved_document = create_document("monthly_budgets", payload, doc_id=doc_id)
    # A successful Firestore PATCH returns the saved document. Compare it with the
    # submitted budget so the UI won't report success if the write did not persist.
    if isinstance(saved_document, dict) and saved_document.get("fields"):
        persisted = from_fs_fields(saved_document.get("fields", {}))
        if persisted.get("month") != month_key:
            raise RuntimeError("Firebase kaydı doğrulanamadı: ay bilgisi eşleşmiyor.")
        if persisted.get("expenses") != payload.get("expenses", {}):
            raise RuntimeError("Firebase yanıtındaki kart tutarları girilen tutarla eşleşmiyor.")
    get_budget.clear()
    # The PATCH response is the saved document. Only do a direct GET if the API omits fields.
    if not (isinstance(saved_document, dict) and saved_document.get("fields")):
        verified_doc = get_document("monthly_budgets", doc_id)
        if not verified_doc:
            raise RuntimeError(f"Firebase bütçe kaydını doğrulayamadı (belge: {doc_id}).")
        if verified_doc.get("expenses", {}) != payload.get("expenses", {}):
            raise RuntimeError("Firebase'den okunan kart tutarları girilen tutarla eşleşmiyor.")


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


def load_cutoffs():
    """Elle girilen kesim tarihleri: {"es": {"2026-12": "2027-01-01"}, "kendi": {...}}"""
    return (get_document("app_meta", f"{UID}_card_cutoffs") or {}).get("cutoffs") or {}


def save_cutoffs(changes):
    """{(kart, yıl, ay): tarih} değişikliklerini kaydet; olağan güne dönen kaydı sil."""
    clear_firestore_caches()
    doc_id = f"{UID}_card_cutoffs"
    existing = get_document("app_meta", doc_id)
    cutoffs = {card: dict(((existing or {}).get("cutoffs") or {}).get(card) or {}) for card in CUTOFF_DAYS}
    for (card, year, month), day in changes.items():
        if day == cutoff_date(card, year, month):
            cutoffs[card].pop(f"{year}-{month:02d}", None)
        else:
            cutoffs[card][f"{year}-{month:02d}"] = day.isoformat()
    payload = {
        "ownerUid": UID, "key": "card_cutoffs", "cutoffs": cutoffs,
        "updatedAt": datetime.now(ZoneInfo("Europe/Istanbul")).isoformat(timespec="seconds"),
    }
    if existing:
        write_document("app_meta", doc_id, payload)
    else:
        create_document("app_meta", payload, doc_id=doc_id)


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


# ---------- Maaş ve ek ders ----------
def load_salary_settings():
    """Zam oranları ve girilen ders saatleri: {"ocak", "temmuz", "uzman", "saat": {"ben": {"2027-01": 76}}}"""
    return get_document("app_meta", f"{UID}_salary") or {}


def save_salary_settings(change):
    clear_firestore_caches()
    doc_id = f"{UID}_salary"
    existing = get_document("app_meta", doc_id)
    settings = {**maas.VARSAYILAN_AYAR, **(existing or {})}
    settings["saat"] = {kisi: dict((settings.get("saat") or {}).get(kisi) or {}) for kisi in maas.KISILER}
    change(settings)
    settings.pop("id", None)
    settings.update(ownerUid=UID, key="salary",
                    updatedAt=datetime.now(ZoneInfo("Europe/Istanbul")).isoformat(timespec="seconds"))
    if existing:
        write_document("app_meta", doc_id, settings)
    else:
        create_document("app_meta", settings, doc_id=doc_id)


def load_gross_income():
    """Brüt yazılan gelirler: {"2027-02": {"Sınav görevi": {"kisi": "ben", "brut": 7100.0}}}"""
    rows = {}
    for row in list_documents("monthly_budgets", UID):
        month = str(row.get("month", ""))
        if month not in rows or row["id"] == budget_id(UID, month):
            rows[month] = row
    return {month: {name: item for name, item in (row.get("grossIncome") or {}).items()
                    if name in (row.get("income") or {})} for month, row in rows.items()}


def calculate_income(month_key, settings):
    """O ay hesaba yatacak tutarlar; hesaplayıcının kapsamadığı aylarda boş."""
    ayar = {key: settings[key] for key in maas.VARSAYILAN_AYAR if settings.get(key) is not None}
    gross = load_gross_income()
    results = {}
    for kisi in maas.KISILER:
        brutler = {month: [float(item["brut"]) for _, item in sorted(items.items()) if item["kisi"] == kisi]
                   for month, items in gross.items()}
        month = maas.hesapla(kisi, ayar, (settings.get("saat") or {}).get(kisi), brutler).get(month_key)
        if not month:
            continue
        for name, (owner, alan) in AUTO_INCOME.items():
            if owner == kisi:
                results[name] = {**month, "kisi": kisi, "alan": alan, "tutar": month[alan]}
        names = [name for name, item in sorted(gross.get(month_key, {}).items()) if item["kisi"] == kisi]
        for name, net in zip(names, month["brutler"]):
            results[name] = {"kisi": kisi, "alan": "brut", "tutar": net,
                             "brut": float(gross[month_key][name]["brut"])}
    return results


def is_auto_income(budget, name):
    if name in (budget.get("grossIncome") or {}):
        return True
    mode = (budget.get("incomeMode") or {}).get(name)
    if mode:
        return mode == "auto"
    return float(budget["income"].get(name) or 0) in OLD_DEFAULT_INCOME[name]


def set_auto_income(name, amount):
    def change(budget):
        budget["income"][name] = float(amount)
        budget["incomeMode"] = {**(budget.get("incomeMode") or {}), name: "auto"}
    return change


def set_gross_income(name, kisi, brut):
    def change(budget):
        budget["income"][name] = float(brut)  # Ekranda ve ay kapanınca netiyle değişir.
        budget["grossIncome"] = {**(budget.get("grossIncome") or {}), name: {"kisi": kisi, "brut": float(brut)}}
    return change


def drop_gross(budget, name):
    if name in (budget.get("grossIncome") or {}):
        budget["grossIncome"] = {k: v for k, v in budget["grossIncome"].items() if k != name}


# ---------- Bütçe işlemleri ----------
def load_budget(month_key):
    """Ayın bütçesini oku; eski kart adlarını ve silinmiş kalemleri düzelt."""
    budget = dict(get_budget(UID, month_key) or default_budget(month_key))
    removed = set(map(str, budget.get("removedExpenses") or []))
    expenses = {str(k): v for k, v in (budget.get("expenses") or {}).items() if str(k) not in removed}
    for old_name, new_name in LEGACY_EXPENSE_NAMES.items():
        if old_name in expenses:
            old_amount = expenses.pop(old_name)
            expenses.setdefault(new_name, old_amount)
    budget.update(income=dict(budget.get("income") or {}), expenses=expenses, removedExpenses=sorted(removed))
    return budget


def change_budget(month_key, change):
    """Kaydın en güncel hâline tek bir değişiklik uygula ve kaydet."""
    clear_firestore_caches()
    budget = load_budget(month_key)
    change(budget)
    save_budget(UID, month_key, budget)


def set_item(kind, name, amount):
    def change(budget):
        budget[kind][name] = float(amount)
        if kind == "expenses":
            budget["removedExpenses"] = [x for x in budget["removedExpenses"] if x != name]
        else:
            drop_gross(budget, name)
        if kind == "income" and name in AUTO_INCOME:
            budget["incomeMode"] = {**(budget.get("incomeMode") or {}), name: "elle"}
    return change


def remove_item(kind, name):
    def change(budget):
        budget[kind].pop(name, None)
        if kind == "income":
            drop_gross(budget, name)
        if kind == "expenses":
            budget["removedExpenses"] = sorted({*budget["removedExpenses"], name})
    return change


def apply_to_future_months(month_key, change):
    """Aynı değişikliği sonraki açık aylara da uygula; kapalı ayları atla."""
    closed = {str(d.get("month", "")) for d in list_documents("app_meta", UID)
              if d.get("closed") and str(d.get("key", "")).startswith("month_closure")}
    now_iso = datetime.now(ZoneInfo("Europe/Istanbul")).isoformat(timespec="seconds")
    saved = {}
    for row in list_documents("monthly_budgets", UID):
        month = str(row.get("month", ""))
        if month not in saved or row["id"] == budget_id(UID, month):
            saved[month] = row
    writes = []
    for month in MONTHS:
        if month <= month_key or month in closed:
            continue
        budget = dict(saved.get(month) or default_budget(month))
        budget.pop("id", None)
        budget.update(ownerUid=UID, month=month, updatedAt=now_iso,
                      income=dict(budget.get("income") or {}), expenses=dict(budget.get("expenses") or {}),
                      removedExpenses=list(budget.get("removedExpenses") or []))
        change(budget)
        writes.append({"update": {"name": f"{FS_DOC_ROOT}/monthly_budgets/{budget_id(UID, month)}",
                                  "fields": to_fs_fields(budget)}})
    if writes:
        fs_request("POST", f"{FS_ROOT}:commit", json={"writes": writes})
    clear_firestore_caches()


def finish(message):
    st.session_state["notice"] = message
    st.rerun()


# ---------- Pencereler ----------
TAX_CHOICES = {
    None: "Elime geçen tutar",
    "ben": "Brüt, benim · vergisini düş",
    "es": "Brüt, eşimin · vergisini düş",
}


def edit_item(month_key, kind, name=None, amount=0.0, meta=None, gross=None):
    is_income = kind == "income"
    can_tax = is_income and month_key.startswith("2027")  # maas.py bu yılı hesaplıyor

    @st.dialog(name or ("Gelir ekle" if is_income else "Ödeme ekle"))
    def window():
        with st.form("kalem", border=False):
            new_name = name or st.text_input("Adı", placeholder="Örn. Sınav görevi" if is_income else "Örn. yeni taksit")
            shown = "" if name is None else f"{float(amount):.2f}".replace(".", ",").removesuffix(",00")
            text = st.text_input("Tutar (TL)", value=shown, placeholder="Örn. 54.000")
            owner = None
            if can_tax:
                owner = st.radio("Bu tutar", list(TAX_CHOICES), format_func=TAX_CHOICES.get,
                                 index=list(TAX_CHOICES).index((gross or {}).get("kisi")))
            hours = None
            if name in EK_DERS_HOURS:
                hours_key, default_hours = EK_DERS_HOURS[name]
                meta_now = meta or {}
                with st.expander("Saatten hesapla"):
                    hours = st.number_input("Saat", min_value=0.0, step=1.0, format="%g",
                                            value=float(meta_now.get(hours_key, default_hours)))
                    rate = st.number_input("Saat ücreti (TL)", min_value=0.0, step=1.0, format="%.2f",
                                           value=float(meta_now.get("unitRate", 220.03)))
                    use_hours = st.form_submit_button("Hesapla ve kaydet", width="stretch")
            future = is_income and st.checkbox("Sonraki aylara da uygula")
            save = st.form_submit_button("Kaydet", type="primary", width="stretch")
            delete = name is not None and st.form_submit_button("Bu kalemi sil", type="tertiary", width="stretch")

        by_hours = hours is not None and use_hours
        if not (save or delete or by_hours):
            return
        try:
            new_name = new_name.strip()
            if not new_name:
                raise ValueError("Kalemin adını yaz.")
            if name is None and new_name in load_budget(month_key)[kind]:
                raise ValueError("Bu adda bir kalem zaten var; listeden ona dokunup değiştir.")
            if delete:
                change = remove_item(kind, new_name)
                message = f"{new_name} silindi."
            else:
                value = round(hours * rate, 2) if by_hours else parse_amount(text)
                change = set_gross_income(new_name, owner, value) if owner else set_item(kind, new_name, value)
                message = f"{new_name}: {money(value)} kaydedildi."

            def change_this_month(budget):
                change(budget)
                if by_hours:
                    budget["ekDersMeta"] = {**(budget.get("ekDersMeta") or {}),
                                            "unitRate": rate, hours_key: hours}

            with st.spinner("Kaydediliyor…"):
                change_budget(month_key, change_this_month)
                if future:
                    apply_to_future_months(month_key, change)
                    message += " Sonraki aylara da uygulandı."
                if owner and not delete:
                    net = calculate_income(month_key, load_salary_settings())[new_name]["tutar"]
                    message = f"{new_name}: {money(value)} brüt, eline {money(net)} geçecek."
        except Exception as exc:
            st.error(str(exc))
            return
        finish(message)

    window()


@st.dialog("Kesim tarihleri")
def edit_cutoffs(cutoffs):
    today = today_tr()
    changes = {}
    with st.form("kesim", border=False):
        for card, label in (("es", "Eşinin kartı"), ("kendi", "Kendi kartın")):
            year, month = editable_cutoff_month(card, today, cutoffs)
            usual = cutoff_date(card, year, month)
            changes[card, year, month] = st.date_input(
                f"{label} (normalde {day_label_tr(usual)})", value=cutoff_date(card, year, month, cutoffs),
                min_value=usual - timedelta(days=10), max_value=usual + timedelta(days=10), format="DD.MM.YYYY")
        st.caption("Yalnızca bu kesim değişir; sonraki aylar olağan gününde kalır.")
        save = st.form_submit_button("Kaydet", type="primary", width="stretch")
    if not save:
        return
    try:
        with st.spinner("Kaydediliyor…"):
            save_cutoffs(changes)
    except Exception as exc:
        st.error(f"Kaydedilemedi: {exc}")
        return
    finish("Kesim tarihleri kaydedildi.")


def edit_auto_income(month_key, name, amount, info):
    """Maaş ve ek ders penceresi: saat gir ya da hesaplanan tutarı kullan."""
    ek_ders = info["alan"] == "ek_ders"
    pay_month = AYLAR_TR[int(month_key[5:]) - 1]
    work_month = AYLAR_TR[int(info["ders_ayi"][5:]) - 1]

    label = DISPLAY_NAMES[name]

    @st.dialog(f"{label} · {pay_month}")
    def window():
        future = False
        with st.form("hesapli", border=False):
            if ek_ders:
                hours = st.number_input(f"{with_suffix(int(info['ders_ayi'][5:]), 'de')} kaç saat derse girildi?", min_value=0.0, max_value=300.0, step=1.0,
                                        format="%g", value=float(info["saat"]))
                st.caption(f"{work_month} ek dersi, {pay_month} parasına eklenir. Kurs saatlerini de buraya kat. Vergisini uygulama düşer.")
                save = st.form_submit_button("Kaydet", type="primary", width="stretch")
            else:
                st.markdown(f"Hesaba yatacak maaş: **{money(info['tutar'])}**")
                st.caption("Zam ve vergiyi uygulama hesaplar.")
                future = st.checkbox("Sonraki aylarda da böyle olsun")
                save = st.form_submit_button("Bu tutarı kullan", type="primary", width="stretch")
        with st.expander("Farklı yattıysa kendim yazayım"):
            with st.form("elle", border=False):
                text = st.text_input("Hesaba yatan tutar (TL)", value=f"{float(amount):.2f}".replace(".", ",").removesuffix(",00"))
                by_hand = st.form_submit_button("Yazdığımı kaydet", width="stretch")
        delete = st.button("Bu kalemi sil", type="tertiary", width="stretch")
        if not (save or by_hand or delete):
            return
        try:
            with st.spinner("Kaydediliyor…"):
                if delete:
                    change_budget(month_key, remove_item("income", name))
                    message = f"{name} silindi."
                elif by_hand:
                    value = parse_amount(text)
                    change_budget(month_key, set_item("income", name, value))
                    message = f"{label}: {money(value)} kaydedildi."
                else:
                    if ek_ders:
                        save_salary_settings(lambda s: s["saat"][info["kisi"]].update({info["ders_ayi"]: float(hours)}))
                    value = calculate_income(month_key, load_salary_settings())[name]["tutar"]
                    change_budget(month_key, set_auto_income(name, value))
                    if future:
                        apply_to_future_months(month_key, set_auto_income(name, value))
                    message = f"{label}: {money(value)}"
        except Exception as exc:
            st.error(str(exc))
            return
        finish(message)

    window()


def salary_settings_form(settings):
    current = {**maas.VARSAYILAN_AYAR, **settings}
    with st.expander("Zam geldiğinde"):
        with st.form("zam", border=False):
            january = st.number_input("Ocak 2027 zammı (%)", min_value=0.0, max_value=200.0, step=0.5, format="%.2f",
                                      value=float(current["ocak"]))
            july = st.number_input("Temmuz 2027 zammı (%)", min_value=0.0, max_value=200.0, step=0.5, format="%.2f",
                                   value=float(current["temmuz"]), help="Belli olunca yaz.")
            expert = st.checkbox("Uzman öğretmen farkım var (Mart 2027'den itibaren)", value=bool(current["uzman"]))
            save = st.form_submit_button("Kaydet", type="primary", width="stretch")
        if not save:
            return
        try:
            save_salary_settings(lambda s: s.update(ocak=january, temmuz=july, uzman=expert))
        except Exception as exc:
            st.error(f"Kaydedilemedi: {exc}")
            return
        finish("Zam oranları kaydedildi; maaş ve ek dersler yeniden hesaplandı.")


def close_month(month_key):
    # Hesaplanan gelirleri sabitle: kapalı ay sonraki zam ve saat girişlerinden etkilenmesin.
    calculated = calculate_income(month_key, load_salary_settings())
    budget = load_budget(month_key)
    def freeze(name, amount):
        if name in AUTO_INCOME:
            return set_auto_income(name, amount)
        return lambda b: b["income"].update({name: amount})

    changes = [freeze(name, info["tutar"]) for name, info in calculated.items()
               if name in budget["income"] and is_auto_income(budget, name)]
    if changes:
        change_budget(month_key, lambda b: [change(b) for change in changes])
    set_month_closure(UID, month_key, True)
    position = MONTHS.index(month_key) + 1
    if position < len(MONTHS):
        st.session_state["go_to"] = MONTHS[position]


def reopen_month(month_key):
    set_month_closure(UID, month_key, False)
    # Eski sürümde kapatılmış kart ekstreleri de ayla birlikte açılır.
    for row in list_documents("statements", UID, filters={"month": month_key}):
        if row.get("closed") or row.get("status") in ("Kesildi", "Ödendi"):
            write_document("statements", row["id"], {"status": "Açık", "closed": False})


# ---------- Ay seçimi ----------
def go_to_month(month_key):
    st.session_state["month"] = month_key


def month_picker(active_month):
    if "go_to" in st.session_state:
        st.session_state["month"] = st.session_state.pop("go_to")
    if "month" not in st.session_state:
        st.session_state["month"] = active_month if active_month in MONTHS else MONTHS[0]
    position = MONTHS.index(st.session_state["month"])
    with st.container(key="ay", horizontal=True, vertical_alignment="center"):
        st.button("‹", key="onceki", help="Önceki ay", disabled=position == 0,
                  on_click=go_to_month, args=(MONTHS[max(position - 1, 0)],))
        month_key = st.selectbox("Ay", MONTHS, key="month", format_func=month_label_tr,
                                 label_visibility="collapsed")
        st.button("›", key="sonraki", help="Sonraki ay", disabled=position == len(MONTHS) - 1,
                  on_click=go_to_month, args=(MONTHS[min(position + 1, len(MONTHS) - 1)],))
    return month_key


# ---------- Sayfa ----------
def item_list(month_key, kind, title, items, order, meta, closed, calculated=None, by_hand=()):
    rank = {name: i for i, name in enumerate(order)}
    with st.container(key=f"kutu_{kind}"):
        st.markdown(f'<div class="baslik {kind}"><span>{title}</span><span>{money(round(sum(items.values())))}</span></div>',
                    unsafe_allow_html=True)
        with st.container(key=f"liste_{kind}"):
            for name in sorted(items, key=lambda n: (rank.get(n, len(rank)), n)):
                info = (calculated or {}).get(name)
                shown = DISPLAY_NAMES.get(name, name)
                if info and info["alan"] == "ek_ders":
                    work_month = AYLAR_TR[int(info["ders_ayi"][5:]) - 1]
                    shown = f"{work_month} ek dersin" if info["kisi"] == "ben" else f"Eşinin {work_month} ek dersi"
                safe_name = re.sub(r"([\\`*_\[\]$:~<>#])", r"\\\1", shown)
                icon = ICONS.get(name, DEFAULT_ICONS[kind])
                if info and info["alan"] == "brut":
                    safe_name += " :gray[(vergisi düştü)]"
                if name in by_hand:
                    safe_name += " :gray[✎]"
                if st.button(f"{icon} {safe_name} **{money(round(items[name]))}**", key=f"{kind}_{name}",
                             width="stretch", disabled=closed):
                    if info and info["alan"] == "brut":
                        edit_item(month_key, kind, name, info["brut"], meta, gross=info)
                    elif info:
                        edit_auto_income(month_key, name, items[name], info)
                    else:
                        edit_item(month_key, kind, name, items[name], meta)
        if st.button("＋ Başka gelir ekle" if kind == "income" else "＋ Başka ödeme ekle", key=f"ekle_{kind}",
                     type="tertiary", width="stretch", disabled=closed):
            edit_item(month_key, kind)


def main():
    if not PROJECT_ID:
        st.error("Firebase ayarları eksik. Streamlit Cloud → App settings → Secrets alanındaki [firebase] bölümünü kontrol edin.")
        st.stop()
    if "notice" in st.session_state:
        st.toast(st.session_state.pop("notice"), icon="✅")

    try:
        cutoffs = load_cutoffs()
        active_month, card_text, use_wife_card = active_spending_status(today_tr(), cutoffs)
        month_key = month_picker(active_month)
        budget = load_budget(month_key)
        closed = bool(get_month_closure(UID, month_key).get("closed"))
        salary_settings = load_salary_settings()
    except Exception as exc:
        st.error("Kayıtlara şu an ulaşılamıyor. İnternetini kontrol edip sayfayı yenile.")
        with st.expander("Teknik ayrıntı"):
            st.code(str(exc))
        st.stop()

    income = {k: float(v or 0) for k, v in budget["income"].items()}
    calculated = calculate_income(month_key, salary_settings)
    by_hand = [name for name in calculated if name in income and not closed and not is_auto_income(budget, name)]
    if not closed:
        income.update({name: info["tutar"] for name, info in calculated.items() if name in income and name not in by_hand})
    expenses = {k: float(v or 0) for k, v in budget["expenses"].items()}
    total_income, total_expenses = sum(income.values()), sum(expenses.values())
    left = total_income - total_expenses
    month_number = int(month_key[5:])
    in_month = with_suffix(month_number, "de")
    paid_share = min(100, round(total_expenses / total_income * 100)) if total_income else (100 if total_expenses else 0)

    if month_key == active_month:
        daily = daily_spending_summary(month_key, left, total_income, cutoffs=cutoffs)
        label, amount = "Günde en fazla", money(round(daily["daily_amount"]))
        if left > 0:
            detail = f'harcayabilirsin · {until(daily["cycle_end"])}, {daily["remaining_days"]} gün'
        elif total_income:
            detail = "Bu ay harcayacak para kalmıyor; ödemeler gelenden fazla."
        else:
            detail = "Önce aşağıya gelecek parayı yaz."
        card = f'<div class="{"kart es" if use_wife_card else "kart"}">{card_text}</div>'
    else:
        label, amount = f"{in_month} elinde kalacak", money(round(left))
        detail, card = f"Bu sayfa {month_label_tr(month_key)} planı, bugünün durumu değil.", ""
    if month_key == active_month:
        today = today_tr()
        st.markdown(f"Bugün **{today.day} {AYLAR_TR[today.month - 1]}**. Şimdi kartla harcadığın para, "
                    f"**15 {in_month} yatacak maaşla** ödenecek.")
    st.markdown(
        f'<div class="ozet"><div class="etiket">{label}</div>'
        f'<div class="tutar{" eksi" if left < 0 else ""}">{amount}</div>'
        f'<div class="etiket">{html.escape(detail)}</div>{card}'
        f'<div class="cubuk"><i style="width:{paid_share}%"></i></div>'
        f'<div class="toplam"><div><span>{in_month} gelecek</span><b>{money(round(total_income))}</b></div>'
        f'<div class="odeme"><span>Ödemelere gidecek</span><b>{money(round(total_expenses))}</b></div>'
        f'<div class="kalan"><span>Sana kalan</span><b>{money(round(left))}</b></div></div></div>',
        unsafe_allow_html=True,
    )
    if active_month != month_key and active_month in MONTHS:
        st.button("Bugünün durumuna dön", type="primary",
                  width="stretch", on_click=go_to_month, args=(active_month,))
    elif st.button("Kartın kesim günü değişti mi?", key="kesim_ac", icon=":material/edit_calendar:", width="stretch"):
        edit_cutoffs(cutoffs)
    if closed:
        st.info(f"{month_label_tr(month_key)} kapalı. Değiştirmek için en alttan yeniden aç.", icon="🔒")

    meta = budget.get("ekDersMeta")
    item_list(month_key, "expenses", f"{in_month} ödenecekler", expenses, EXPENSE_ORDER, meta, closed)
    item_list(month_key, "income", f"{in_month} gelecek para", income, INCOME_ORDER, meta, closed, calculated, by_hand)

    salary_settings_form(salary_settings)
    with st.expander("Ay notu ve ay kapatma"):
        with st.form(f"not_{month_key}", border=False):
            notes = st.text_area("Ay notu", value=budget.get("notes", ""), disabled=closed)
            save_notes = st.form_submit_button("Notu kaydet", disabled=closed)
        toggle = st.button("Ayı yeniden aç" if closed else "Ayı kapat", key="ay_kapat", width="stretch",
                           help="Kapalı ayın tutarları değiştirilemez; istediğinde yeniden açabilirsin.")
        try:
            if save_notes:
                change_budget(month_key, lambda b: b.update(notes=notes))
                message = "Not kaydedildi."
            elif toggle and closed:
                reopen_month(month_key)
                message = f"{month_label_tr(month_key)} yeniden açıldı."
            elif toggle:
                close_month(month_key)
                message = f"{month_label_tr(month_key)} kapatıldı."
            else:
                return
        except Exception as exc:
            st.error(f"Kaydedilemedi: {exc}")
            return
        finish(message)


main()
