import base64
import html as html_lib
import json
import os
import re
import time
import hashlib
from collections import Counter
from datetime import datetime, timedelta, timezone

import altair as alt
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi

st.set_page_config(
    page_title="CAMXI Media - Nghiên Cứu & So Sánh Kênh YouTube",
    page_icon="🍊",
    layout="wide"
)

LOGO_B64 = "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"
TEAM_B64 = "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DyOAk1KSjJfp7gBwyB//+MdLXnvttf22bt1qlEoljBo1Co2NjW8ee+yx6QkTJtwN4OHvXvqdp2/+5Q2zp0zZS6RSKUYIhRQMPT09YIzBsixMmzYN5R6jXC6PXD4FIRwQ4onOUcpACKlUOyilYFJC13XouoFCIS+3bN8lIpEImz9/fu9pp512zVFHHXV/oVC4KpvN/rS5uXlVdbn871gmk6ktFovRESNGtK1YseIPl112Wc27774L13VFc3MzotEooZQSy7Jkb2+vZIzRuXPn4rXXXkMwGEQ4HEYul4OUslJ5K4O38t8ZY5XeTM83OFxugXPhyeQrKmpqGuC6LlRVFZFIBAxSwr+mFAIdXd1IZTLsS1/6Ei644ILTYrHYXVJKtgeAGzpT7p9qy5YtU+bPn++m0wM/jsVq7at/dNV+v7vj9iNrdcPZa+x4qugaXf3mm0RIiVBMw8DAAIrFoj8WQAdjzPNNxio0U0hAURkIVSA4IGS5eilAsDveI4SASQEJIBaLoa62FlbRguBCBgxDOo4tB7IF0pPKEMUIkNHjx6W/e+llfzzkkEPvJ4TctycIrXrBh9uklPFisTguFAqt2rlzZ/OoUaNsACMBnAhgB4DNAOZffe01511zzc9qxtQ3EOG6oqu3j9UnanHp9y4xb/rlTcb6NW+L/WbPpOnBLiU0jaGaSjgurFwhm8t7vY9q4Hq+11m1X3e+0s54pT544f+4zO/73v/zC2333X3hI/fcf+rVV/3i1/847vWvf+29f/vKV94Z+X84w+u/W+8/4s3X3r3t7987a7b7rq1p6dn5eLFy9QLLz3/jU+858K599xzzw2XXnjRee+49NJ3fv3rv/jOda+6+oq3/vQnz41+4hOf+Mq8884/56qrvnHtW978xle89KKLr4vEYv8H4D3NZnM2gJ0AbgZw6bPPPvuz73z320u/ceVVPz377LNf9/Of//z8//3f/0lPPfXUV+6+++77jj/++NN++tOfHr333nuf8I//+I8fvuCCC9957rnnfvZzn/vcJ970pjf9Y1tb278B0ID6l7/85Rdvuukm84YbbnzvO9/5zp7zzz//kG9/+9vv/tM//dO7r7/++r8cffTR57/1rW+de+SRR373rW996/zLLrvshJNOOumGww47bO3ll19+5RlnnHHxW9/61sVnn332j77zne+86dRTT73o0EMPPf6LX/ziX2699dYvLly48G9CiOsA/A5AD4BLPvWpT33i2muvvfgd73jHxZdffvm1v/jFL/7l+te/fuPFF1/8yHPPPTf33nvvu+l73/veK26//fZ/OPnkk+9829ve9r5TTjnl6K9//evP/N3f/d3/XHnllV++5pprvvv444+/oK+v7/92+8/+39P+fwB4e/1r976X6wAAAABJRU5ErkJggg=="

CHAT_FILE = "camxi_team_chat.json"
NOTES_FILE = "camxi_update_notes.json"
PRESENCE_FILE = "camxi_online_presence.json"
CONFIG_FILE = "camxi_app_config.json"
ONLINE_TIMEOUT_SECONDS = 25

DEFAULT_SHARED_EMAILS = [
    "tuanvu.art2312@gmail.com",
    "long.nguyen20070724@gmail.com",
    "nphphuong1201@gmail.com",
    "phuongthaocassie@gmail.com",
    "nguyenngoclinh14092000@gmail.com",
    "lethitramy090702@gmail.com",
    "hadinhcanh18052004@gmail.com",
    "trdong196@gmail.com",
    "hadinhcanh18052000@gmail.com",
    "lothenam@gmail.com"
]

ADMIN_EMAILS = {
    "nphphuong1201@gmail.com",
    "tuanvu.art2312@gmail.com"
}

DEFAULT_MY_CHANNELS_LIST = [
    "https://www.youtube.com/@ChucNguyenLittleLife",
    "https://www.youtube.com/@AnThusDiary"
]

DEFAULT_COMPETITORS_LIST = [
    "@Ting-DailylifeinChina",
    "@HueHueLife",
    "@LinhLinhLife",
    "@ThusLife"
]

DEFAULT_NICHE_QUERY = '("tiny apartment" | "budget makeover" | "solo living" | "small apartment") (Vietnam | China | "in Vietnam" | "in China")'


def sync_file_to_github(filepath, content_str, commit_msg):
    """Tự động đồng bộ file JSON lên GitHub repo nếu có cấu hình GITHUB_TOKEN & GITHUB_REPO trong Streamlit Secrets."""
    gh_token = st.secrets.get("GITHUB_TOKEN", "")
    gh_repo = st.secrets.get("GITHUB_REPO", "")
    gh_branch = st.secrets.get("GITHUB_BRANCH", "main")
    if not gh_token or not gh_repo:
        return False, "no_github_secret"
    api_url = f"https://api.github.com/repos/{gh_repo}/contents/{filepath}"
    headers = {
        "Authorization": f"Bearer {gh_token}",
        "Accept": "application/vnd.github+json"
    }
    try:
        sha = None
        get_resp = requests.get(api_url, headers=headers, params={"ref": gh_branch}, timeout=10)
        if get_resp.status_code == 200:
            sha = get_resp.json().get("sha")
        payload = {
            "message": commit_msg,
            "content": base64.b64encode(content_str.encode("utf-8")).decode("utf-8"),
            "branch": gh_branch
        }
        if sha:
            payload["sha"] = sha
        put_resp = requests.put(api_url, headers=headers, json=payload, timeout=15)
        return (put_resp.status_code in [200, 201]), f"HTTP {put_resp.status_code}"
    except Exception as e:
        return False, str(e)


def load_json_data(filepath, default_data):
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default_data
    return default_data


def save_json_data(filepath, data):
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_app_config():
    default_cfg = {
        "my_channels": list(DEFAULT_MY_CHANNELS_LIST),
        "competitor_channels": list(DEFAULT_COMPETITORS_LIST),
        "niche_query": DEFAULT_NICHE_QUERY,
        "strict_origin": True,
        "days_ago": 7,
        "top_n": 50,
        "shared_emails": list(DEFAULT_SHARED_EMAILS)
    }
    data = load_json_data(CONFIG_FILE, default_cfg)
    if not isinstance(data, dict):
        return default_cfg
    for k, v in default_cfg.items():
        if k not in data:
            data[k] = v
    return data


def save_app_config(cfg, commit_msg="Update CAMXI dashboard config"):
    save_json_data(CONFIG_FILE, cfg)
    try:
        json_str = json.dumps(cfg, ensure_ascii=False, indent=2)
        sync_file_to_github(CONFIG_FILE, json_str, commit_msg)
    except Exception:
        pass


def parse_channel_lines(raw_text):
    lines = []
    seen = set()
    for line in raw_text.splitlines():
        clean = line.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            lines.append(clean)
    return lines


def get_vn_time():
    vn_tz = timezone(timedelta(hours=7))
    return datetime.now(vn_tz).strftime("%H:%M - %d/%m/%Y")


def parse_email_list(raw_text):
    tokens = re.split(r"[\n,;\s]+", raw_text.strip())
    emails = []
    seen = set()
    for t in tokens:
        clean = t.strip().lower()
        if clean and "@" in clean and "." in clean.split("@")[-1] and clean not in seen:
            seen.add(clean)
            emails.append(clean)
    return emails


def get_unread_messages_count(user_email):
    if not user_email:
        return 0
    messages = load_json_data(CHAT_FILE, [])
    if not isinstance(messages, list):
        return 0
    seen_map = load_json_data("camxi_seen_msg_map.json", {})
    if not isinstance(seen_map, dict):
        seen_map = {}
    last_seen_id = int(seen_map.get(user_email.strip().lower(), 0))
    return sum(
        1 for m in messages
        if int(m.get("id", 0)) > last_seen_id and str(m.get("sender", "")).strip().lower() != user_email.strip().lower()
    )


def mark_messages_as_read(user_email):
    if not user_email:
        return
    messages = load_json_data(CHAT_FILE, [])
    max_id = max([int(m.get("id", 0)) for m in messages], default=0) if isinstance(messages, list) else 0
    seen_map = load_json_data("camxi_seen_msg_map.json", {})
    if not isinstance(seen_map, dict):
        seen_map = {}
    clean_em = user_email.strip().lower()
    if int(seen_map.get(clean_em, 0)) < max_id:
        seen_map[clean_em] = max_id
        save_json_data("camxi_seen_msg_map.json", seen_map)


def make_mail_passcode(email_str):
    digest = hashlib.sha256(f"camxi_mail_lock::{email_str.strip().lower()}".encode("utf-8")).hexdigest()
    return digest[:6].upper()


def update_and_get_online_users(current_email):
    if "client_sid" not in st.session_state:
        st.session_state["client_sid"] = f"sid_{int(time.time() * 1000)}_{os.getpid()}_{id(st.session_state)}"

    now_ts = time.time()
    presence_data = load_json_data(PRESENCE_FILE, {})
    if not isinstance(presence_data, dict):
        presence_data = {}

    presence_data[st.session_state["client_sid"]] = {
        "email": current_email,
        "last_seen": now_ts
    }

    active_entries = [
        info for sid, info in presence_data.items()
        if (now_ts - info.get("last_seen", 0)) <= ONLINE_TIMEOUT_SECONDS
    ]

    cleaned_dict = {
        sid: info for sid, info in presence_data.items()
        if (now_ts - info.get("last_seen", 0)) <= ONLINE_TIMEOUT_SECONDS
    }
    save_json_data(PRESENCE_FILE, cleaned_dict)

    seen_emails = []
    for entry in active_entries:
        em = entry.get("email", "").strip().lower()
        if em and em not in seen_emails:
            seen_emails.append(em)
    return seen_emails


def play_notification_sound_and_toast(sender, tag, text):
    st.toast(f"🔔 Tin nhắn mới từ **{sender}** [{tag}]: {text[:70]}", icon="💬")
    components.html(
        """
        <script>
        try {
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            if (AudioCtx) {
                const ctx = new AudioCtx();
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'sine';
                osc.frequency.setValueAtTime(880, ctx.currentTime);
                osc.frequency.exponentialRampToValueAtTime(1174.66, ctx.currentTime + 0.14);
                gain.gain.setValueAtTime(0.08, ctx.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.25);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start();
                osc.stop(ctx.currentTime + 0.26);
            }
        } catch (e) {}
        </script>
        """,
        height=0,
    )


st.markdown("""
<style>
    .camxi-header {
        background: linear-gradient(135deg, #FFFDF9 0%, #F7ECDA 100%);
        border: 2px solid #E6C89C;
        border-radius: 18px;
        padding: 18px 24px 0px 24px;
        margin-bottom: 20px;
        box-shadow: 0 4px 14px rgba(210, 133, 30, 0.08);
    }
    .camxi-title {
        color: #2E4C3B;
        font-size: 28px;
        font-weight: 800;
        margin: 0;
        line-height: 1.2;
    }
    .camxi-subtitle {
        color: #B86B11;
        font-size: 15px;
        font-weight: 600;
        margin-top: 6px;
        margin-bottom: 12px;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1.5px solid #E8D5B7;
        border-left: 5px solid #D2851E;
        padding: 14px 18px;
        border-radius: 12px;
        box-shadow: 0 2px 6px rgba(46, 76, 59, 0.04);
    }
    div[data-testid="stMetric"] label {
        color: #5A6E62 !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #2E4C3B !important;
        font-weight: 800 !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: #F2E8D8;
        padding: 6px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 18px;
        font-weight: 700;
        color: #2E4C3B;
    }
    .stTabs [aria-selected="true"] {
        background-color: #D2851E !important;
        color: #FFFFFF !important;
    }
    .sidebar-logo-box {
        text-align: center;
        padding: 8px 0 14px 0;
        border-bottom: 1.5px dashed #DEC49E;
        margin-bottom: 14px;
    }
    .sidebar-brand-name {
        color: #2E4C3B;
        font-size: 18px;
        font-weight: 800;
        letter-spacing: 1px;
        margin-top: 8px;
    }
    .online-bar {
        background-color: #F5EFE4;
        border: 1px solid #E2CBA9;
        border-radius: 10px;
        padding: 8px 12px;
        margin-bottom: 10px;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
    }
    .online-count-badge {
        background-color: #2E4C3B;
        color: #FFFFFF;
        font-size: 12px;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 12px;
    }
    .online-user-chip {
        background-color: #FFFFFF;
        border: 1px solid #D9BE96;
        color: #2E4C3B;
        font-size: 12px;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 12px;
    }
    .new-msg-banner {
        background: linear-gradient(90deg, #FFF4E2 0%, #F7E4C3 100%);
        border: 1.5px solid #D2851E;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 10px;
        color: #2E4C3B;
        font-weight: 700;
        font-size: 13.5px;
    }
    .chat-card {
        background-color: #FFFDF9;
        border: 1px solid #E8D5B7;
        border-left: 4px solid #2E4C3B;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 10px;
    }
    .chat-card-mine {
        background-color: #FDF3E4;
        border: 1px solid #E6C89C;
        border-left: 4px solid #D2851E;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 10px;
    }
    .chat-meta {
        font-size: 12px;
        color: #6B7B70;
        margin-bottom: 4px;
    }
    .chat-sender {
        font-weight: 800;
        color: #2E4C3B;
        font-size: 13.5px;
    }
    .chat-tag {
        background-color: #2E4C3B;
        color: #FFFDF9;
        padding: 2px 8px;
        border-radius: 10px;
        font-size: 11px;
        margin-left: 6px;
    }
    .tab-unread-pill {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 20px;
        height: 20px;
        padding: 0 6px;
        margin-left: 7px;
        border-radius: 999px;
        background-color: #E53935;
        color: #FFFFFF;
        font-size: 11.5px;
        font-weight: 800;
        line-height: 1;
        box-shadow: 0 2px 6px rgba(229, 57, 53, 0.35);
    }
    .chat-text {
        color: #1F2D24;
        font-size: 14px;
        line-height: 1.45;
        margin: 0;
    }
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="camxi-header">
    <div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px;">
        <div style="flex: 1.2; min-width: 280px; padding-bottom: 16px;">
            <p class="camxi-title">🍊 CAMXI MARKET INTELLIGENCE</p>
            <p class="camxi-subtitle">Hệ Thống Theo Dõi Đối Thủ, So Sánh Kênh Nhà & Thảo Luận Nội Bộ</p>
            <span style="background:#2E4C3B; color:#FAF6F0; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:600;">
                Creator VN & Trung Quốc ➔ Khán Giả US | Benchmark Camxi
            </span>
        </div>
        <div style="flex: 1.8; min-width: 320px; text-align: right;">
            <img src="data:image/png;base64,{TEAM_B64}" style="max-width: 100%; height: auto; border-radius: 12px; display: block; margin-left: auto;" />
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

default_yt_key = st.secrets.get("YOUTUBE_API_KEY", "")
default_gemini_key = st.secrets.get("GEMINI_API_KEY", "")

VN_MARKERS = [
    "vietnam", "viet nam", "hanoi", "ha noi", "saigon", "sai gon",
    "ho chi minh", "da nang", "dalat", "da lat", "vietnamese"
]
CN_MARKERS = [
    "china", "shenzhen", "shanghai", "beijing", "guangzhou", "chengdu",
    "hangzhou", "chongqing", "taobao", "temu", "chinese"
]

TOPIC_RULES = [
    ("Cải tạo & Làm mới tiết kiệm", ["makeover", "reset", "under $", "$", "budget", "transform", "turn", "turning", "more like home", "feel like home", "feel cozy"]),
    ("Dọn dẹp & Chăm sóc nhà", ["clean", "cleaned", "cleaning", "empty", "organize", "organizing", "declutter", "tiring day", "smudging"]),
    ("Đi chợ, Nấu ăn & Chi phí sống", ["market", "grocery", "walmart", "cooking", "cook", "meal", "meals", "what life costs", "shopping", "essentials"]),
    ("Sống một mình & Chữa lành", ["alone", "solo", "quiet", "peaceful", "simple life", "cozy", "weekend", "daily life", "diary"])
]


def classify_topic(title):
    t = title.lower()
    matched = []
    for label, keywords in TOPIC_RULES:
        if any(k in t for k in keywords):
            matched.append(label)
    return " + ".join(matched[:2]) if matched else "Vlog Đời Sống Chung"


def extract_hooks(df):
    prices = []
    sizes = []
    for title in df["Tiêu đề Video"]:
        prices.extend(re.findall(r"\$\d+", title))
        sizes.extend(re.findall(r"\d+\s?m²|\d+\s?sqm|\d+\s?m2", title, flags=re.IGNORECASE))
    return Counter(prices).most_common(8), Counter(sizes).most_common(8)


def ask_gemini(api_key, prompt_text):
    models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash"]
    headers = {"Content-Type": "application/json"}
    payload = {"contents": [{"parts": [{"text": prompt_text}]}]}
    errors = []
    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=(10, 60))
            if response.status_code == 200:
                data = response.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and parts[0].get("text"):
                        return parts[0]["text"]
            errors.append(f"{model_name} -> HTTP {response.status_code}")
        except Exception as e:
            errors.append(f"{model_name} -> {type(e).__name__}")
    return "⚠️ Máy chủ Gemini AI đang bận tạm thời, bạn hãy dùng bảng & biểu đồ tự động phía trên hoặc thử lại sau ít phút nhé! (" + ", ".join(errors) + ")"


def detect_origin(snippet):
    country_code = snippet.get("country", "").upper()
    text_blob = (
        snippet.get("title", "") + " " +
        snippet.get("description", "") + " " +
        snippet.get("customUrl", "")
    ).lower()
    if country_code == "VN" or any(m in text_blob for m in VN_MARKERS):
        return "🇻🇳 Việt Nam"
    if country_code in ["CN", "HK", "TW"] or any(m in text_blob for m in CN_MARKERS):
        return "🇨🇳 Trung Quốc"
    return None


def is_english_title(title):
    ascii_chars = sum(1 for c in title if ord(c) < 128 and c.isalpha())
    total_alpha = sum(1 for c in title if c.isalpha())
    return True if total_alpha == 0 else (ascii_chars / total_alpha) >= 0.7


def resolve_channel_id(youtube, raw_input):
    text = raw_input.strip()
    if not text:
        return None
    if "youtube.com/channel/" in text:
        return text.split("youtube.com/channel/")[-1].split("/")[0].split("?")[0]
    if "youtube.com/@" in text:
        text = "@" + text.split("youtube.com/@")[-1].split("/")[0].split("?")[0]
    if not text.startswith("@"):
        text = "@" + text
    res = youtube.channels().list(part="id", forHandle=text).execute()
    return res["items"][0]["id"] if res.get("items") else None


def _format_ts(seconds_val) -> str:
    try:
        sec = int(float(seconds_val))
        if sec < 0:
            sec = 0
        h = sec // 3600
        m = (sec % 3600) // 60
        s = sec % 60
        return f"{h}:{m:02d}:{s:02d}" if h > 0 else f"{m}:{s:02d}"
    except Exception:
        return ""


def fetch_youtube_transcript_with_timestamps(video_id: str) -> str:
    """Kéo bản chép lời YouTube kèm mốc thời gian."""
    # 1. Thử youtube_transcript_api (tương thích cả phiên bản mới và cũ)
    try:
        api = YouTubeTranscriptApi()
        if hasattr(api, "fetch"):
            fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB", "vi", "zh-Hans", "zh-Hant"])
            lines = []
            for seg in fetched:
                txt = getattr(seg, "text", None)
                start = getattr(seg, "start", None)
                if txt is None and isinstance(seg, dict):
                    txt = seg.get("text", "")
                    start = seg.get("start")
                clean_txt = re.sub(r"\s+", " ", html_lib.unescape(str(txt or ""))).strip()
                if clean_txt:
                    ts = _format_ts(start)
                    lines.append(f"[{ts}] {clean_txt}" if ts else clean_txt)
            if lines:
                return "\n".join(lines)
    except Exception:
        pass

    try:
        raw_list = YouTubeTranscriptApi.get_transcript(
            video_id, languages=["en", "en-US", "en-GB", "vi", "zh-Hans", "zh-Hant"]
        )
        lines = []
        for item in raw_list:
            clean_txt = re.sub(r"\s+", " ", html_lib.unescape(str(item.get("text", "")))).strip()
            if clean_txt:
                ts = _format_ts(item.get("start"))
                lines.append(f"[{ts}] {clean_txt}" if ts else clean_txt)
        if lines:
            return "\n".join(lines)
    except Exception:
        pass

    # 2. Fallback qua trang watch / captionTracks / InnerTube player
    try:
        session = requests.Session()
        web_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9,vi;q=0.8",
        }
        watch_html = session.get(f"https://www.youtube.com/watch?v={video_id}", headers=web_headers, timeout=15).text

        cap_match = re.search(r'"captionTracks"\s*:\s*(\[.*?\])', watch_html)
        if cap_match:
            tracks = json.loads(cap_match.group(1))
            if tracks:
                chosen = None
                for pref in ("en", "vi"):
                    for tr in tracks:
                        if str(tr.get("languageCode", "")).startswith(pref):
                            chosen = tr
                            break
                    if chosen:
                        break
                chosen = chosen or tracks[0]
                base_url = html_lib.unescape(chosen.get("baseUrl", ""))
                if base_url:
                    if "fmt=" not in base_url:
                        base_url += "&fmt=json3"
                    cap_resp = session.get(base_url, headers=web_headers, timeout=15)
                    if cap_resp.status_code == 200 and cap_resp.text.strip():
                        try:
                            jdata = cap_resp.json()
                            lines = []
                            for ev in jdata.get("events", []):
                                start_ms = ev.get("tStartMs")
                                segs = ev.get("segs", [])
                                txt = "".join([s.get("utf8", "") for s in segs])
                                clean_txt = re.sub(r"\s+", " ", html_lib.unescape(txt)).strip()
                                if clean_txt and clean_txt != "\n":
                                    ts = _format_ts((start_ms or 0) / 1000) if start_ms is not None else ""
                                    lines.append(f"[{ts}] {clean_txt}" if ts else clean_txt)
                            if lines:
                                return "\n".join(lines)
                        except Exception:
                            xml_matches = re.findall(r'<text([^>]*)>(.*?)</text>', cap_resp.text, flags=re.DOTALL)
                            lines = []
                            for attrs, inner in xml_matches:
                                st_m = re.search(r'start="([\d.]+)"', attrs)
                                ts = _format_ts(st_m.group(1)) if st_m else ""
                                clean_txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html_lib.unescape(inner))).strip()
                                if clean_txt:
                                    lines.append(f"[{ts}] {clean_txt}" if ts else clean_txt)
                            if lines:
                                return "\n".join(lines)

        key_m = re.search(r'"INNERTUBE_API_KEY"\s*:\s*"([^"]+)"', watch_html)
        ctx_m = re.search(r'"INNERTUBE_CONTEXT"\s*:\s*(\{.*?\})\s*,\s*"INNERTUBE_CONTEXT_CLIENT_NAME"', watch_html)
        if key_m:
            api_key_yt = key_m.group(1)
            innertube_ctx = json.loads(ctx_m.group(1)) if ctx_m else {
                "client": {"clientName": "WEB", "clientVersion": "2.20260101.01.00", "hl": "en", "gl": "US"}
            }
            player_resp = session.post(
                f"https://www.youtube.com/youtubei/v1/player?key={api_key_yt}",
                headers={**web_headers, "Content-Type": "application/json"},
                json={"context": innertube_ctx, "videoId": video_id},
                timeout=15
            )
            if player_resp.status_code == 200:
                p_json = player_resp.json()
                p_tracks = (
                    p_json.get("captions", {})
                    .get("playerCaptionsTracklistRenderer", {})
                    .get("captionTracks", [])
                )
                if p_tracks:
                    chosen = next((t for t in p_tracks if str(t.get("languageCode", "")).startswith("en")), p_tracks[0])
                    b_url = html_lib.unescape(chosen.get("baseUrl", "")) + "&fmt=json3"
                    c_r = session.get(b_url, headers=web_headers, timeout=15)
                    if c_r.status_code == 200:
                        lines = []
                        for ev in c_r.json().get("events", []):
                            txt = "".join([s.get("utf8", "") for s in ev.get("segs", [])])
                            clean_txt = re.sub(r"\s+", " ", html_lib.unescape(txt)).strip()
                            if clean_txt:
                                ts = _format_ts((ev.get("tStartMs") or 0) / 1000)
                                lines.append(f"[{ts}] {clean_txt}" if ts else clean_txt)
                        if lines:
                            return "\n".join(lines)
    except Exception:
        pass

    return ""


def translate_transcript_to_vi(text: str, gemini_api_key: str = "") -> str:
    """Dịch bản chép lời sang tiếng Việt, giữ mốc thời gian nếu có."""
    if not text.strip():
        return ""

    chunk_size = 2400
    chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]

    if gemini_api_key:
        translated_chunks = []
        for ch in chunks:
            prompt_tr = (
                "Dịch tự nhiên, mạch lạc bản chép lời video YouTube dưới đây sang tiếng Việt. "
                "Giữ nguyên các mốc thời gian dạng [0:00], số đo, giá tiền, không thêm lời bình luận ngoài lề:\n\n"
                f"{ch}"
            )
            res_ai = ask_gemini(gemini_api_key, prompt_tr)
            if res_ai.startswith("⚠️"):
                translated_chunks = []
                break
            translated_chunks.append(res_ai.strip())
        if translated_chunks:
            return "\n\n".join(translated_chunks)

    vi_parts = []
    for ch in chunks:
        try:
            resp = requests.get(
                "https://translate.googleapis.com/translate_a/single",
                params={"client": "gtx", "sl": "auto", "tl": "vi", "dt": "t", "q": ch},
                timeout=15
            )
            if resp.status_code == 200:
                data = resp.json()
                seg_vi = "".join([part[0] for part in data[0] if part and part[0]])
                vi_parts.append(seg_vi.strip())
            else:
                vi_parts.append(ch)
        except Exception:
            vi_parts.append(ch)
    return "\n\n".join([p for p in vi_parts if p])


@st.fragment(run_every=4)
def render_team_chat(current_email, enable_sound_alert=True):
    online_emails = update_and_get_online_users(current_email)
    online_count = len(online_emails)
    chips_html = "".join([
        f'<span class="online-user-chip">🟢 {em}</span>'
        for em in online_emails
    ])
    st.markdown(f"""
    <div class="online-bar">
        <span class="online-count-badge">🟢 {online_count} người đang online</span>
        {chips_html}
    </div>
    """, unsafe_allow_html=True)

    default_msgs = [
        {
            "id": 1001,
            "sender": "nphphuong1201@gmail.com",
            "tag": "📢 Thông báo",
            "text": "Chào mọi người! Mỗi người đăng nhập đúng email chia sẻ trang tính của mình để chat và gửi đề xuất update nhé.",
            "time": "Hệ thống"
        }
    ]
    messages = load_json_data(CHAT_FILE, default_msgs)
    max_msg_id = max([m.get("id", 0) for m in messages], default=0)

    if "last_seen_msg_id" not in st.session_state:
        st.session_state["last_seen_msg_id"] = max_msg_id
        st.session_state["new_msg_alert"] = None

    new_incoming = [
        m for m in messages
        if m.get("id", 0) > st.session_state["last_seen_msg_id"] and m.get("sender") != current_email
    ]
    if new_incoming:
        latest_in = new_incoming[-1]
        st.session_state["last_seen_msg_id"] = max_msg_id
        st.session_state["new_msg_alert"] = (
            f"🔔 Tin nhắn mới ({len(new_incoming)}) từ **{latest_in.get('sender')}** "
            f"[{latest_in.get('tag', '')}]: {latest_in.get('text')}"
        )
        if enable_sound_alert:
            play_notification_sound_and_toast(
                latest_in.get("sender", "Email"),
                latest_in.get("tag", "💬 Chung"),
                latest_in.get("text", "")
            )

    if st.session_state.get("new_msg_alert"):
        al_col1, al_col2 = st.columns([5, 1])
        with al_col1:
            st.markdown(f'<div class="new-msg-banner">{st.session_state["new_msg_alert"]}</div>', unsafe_allow_html=True)
        with al_col2:
            if st.button("Tắt báo", key="dismiss_msg_alert", use_container_width=True):
                st.session_state["new_msg_alert"] = None
                st.rerun(scope="fragment")

    chat_box = st.container(height=390, border=True)
    with chat_box:
        if not messages:
            st.caption("Chưa có tin nhắn nào. Hãy là người đầu tiên mở lời!")
        else:
            for msg in messages[-60:]:
                sender_id = msg.get("sender", "")
                is_me = (sender_id == current_email)
                card_cls = "chat-card-mine" if is_me else "chat-card"
                st.markdown(f"""
                <div class="{card_cls}">
                    <div class="chat-meta">
                        <span class="chat-sender">{sender_id}</span>
                        <span class="chat-tag">{msg.get('tag', '💬 Chung')}</span>
                        <span style="float:right;">{msg.get('time', '')}</span>
                    </div>
                    <p class="chat-text">{msg.get('text', '')}</p>
                </div>
                """, unsafe_allow_html=True)

    with st.form("camxi_chat_form", clear_on_submit=True):
        c_tag, c_msg, c_send = st.columns([1.2, 3.3, 1])
        with c_tag:
            msg_tag = st.selectbox(
                "Chủ đề",
                ["💬 Chung", "💡 Ý tưởng", "📊 Dữ liệu", "🎬 Kịch bản", "✂️ Edit"],
                label_visibility="collapsed"
            )
        with c_msg:
            msg_input = st.text_input(
                "Nội dung tin nhắn",
                placeholder=f"Nhắn tin với email {current_email}...",
                label_visibility="collapsed"
            )
        with c_send:
            submitted = st.form_submit_button("Gửi 📨", use_container_width=True, type="primary")

        if submitted and msg_input.strip():
            latest_msgs = load_json_data(CHAT_FILE, messages)
            next_id = max([m.get("id", 0) for m in latest_msgs], default=1000) + 1
            latest_msgs.append({
                "id": next_id,
                "sender": current_email,
                "tag": msg_tag,
                "text": msg_input.strip(),
                "time": get_vn_time()
            })
            save_json_data(CHAT_FILE, latest_msgs)
            st.session_state["last_seen_msg_id"] = next_id
            st.rerun(scope="fragment")


def render_team_workspace():
    st.subheader("💬 Không Gian Thảo Luận & Đề Xuất Update Phiên Bản Mới")

    if "verified_mail_session" not in st.session_state:
        st.session_state["verified_mail_session"] = None

    app_cfg = load_app_config()
    if "locked_shared_emails" not in st.session_state:
        st.session_state["locked_shared_emails"] = list(app_cfg.get("shared_emails", DEFAULT_SHARED_EMAILS))

    verified_email = st.session_state.get("verified_mail_session")
    is_page_admin = (verified_email in ADMIN_EMAILS)

    with st.expander("📧 Danh sách email được chia sẻ trang tính (Khóa — Chỉ quản lý trang chỉnh được)", expanded=False):
        st.caption("🔒 Mục này đang được khóa cho quản lý trang.")
        for idx_em, em_item in enumerate(st.session_state["locked_shared_emails"], 1):
            st.markdown(f"`{idx_em:02d}.` **{em_item}**")

        if is_page_admin:
            st.divider()
            st.markdown("**🛠️ Chỉnh sửa danh sách email (Quyền quản lý trang):**")
            admin_raw_emails = st.text_area(
                "Cập nhật danh sách email (mỗi email 1 dòng):",
                value="\n".join(st.session_state["locked_shared_emails"]),
                height=160,
                key="admin_shared_emails_editor"
            )
            if st.button("💾 Lưu Danh Sách Email Mới", type="primary"):
                parsed_new = parse_email_list(admin_raw_emails)
                if parsed_new:
                    st.session_state["locked_shared_emails"] = parsed_new
                    cur_cfg = load_app_config()
                    cur_cfg["shared_emails"] = parsed_new
                    save_app_config(cur_cfg, "Update shared emails list")
                    st.success("Đã lưu cố định danh sách email thành công!")
                    st.rerun()
                else:
                    st.error("Danh sách email không hợp lệ!")

    shared_emails = st.session_state["locked_shared_emails"]

    if not verified_email:
        st.markdown("### 🔐 Xác Thực Email Chia Sẻ Trang Tính Trước Khi Chat")
        st.caption("Mỗi người nhập đúng email trang tính của mình và xác nhận mã xác thực để tránh chọn nhầm hoặc mạo danh email người khác.")

        v_col1, v_col2, v_col3 = st.columns([1.8, 1.5, 1.2])
        with v_col1:
            input_mail = st.text_input(
                "Email chia sẻ trang tính của bạn *",
                placeholder="ví dụ: nphphuong1201@gmail.com",
                key="login_mail_input"
            )
        with v_col2:
            clean_candidate = input_mail.strip().lower()
            expected_code = make_mail_passcode(clean_candidate) if ("@" in clean_candidate and "." in clean_candidate.split("@")[-1]) else ""
            if expected_code:
                st.caption(f"Mã xác thực của **{clean_candidate}**: `{expected_code}`")
            entered_code = st.text_input(
                "Nhập mã xác thực *",
                placeholder="Gõ 6 ký tự mã bên trên",
                key="login_code_input"
            )
        with v_col3:
            st.write("")
            st.write("")
            login_btn = st.button("🔓 Xác Nhận Vào Chat", type="primary", use_container_width=True)

        if login_btn:
            if not clean_candidate or "@" not in clean_candidate or "." not in clean_candidate.split("@")[-1]:
                st.error("⚠️ Vui lòng nhập địa chỉ email hợp lệ!")
            elif clean_candidate not in shared_emails:
                st.error("⚠️ Email này chưa có trong danh sách email được chia sẻ trang tính!")
            elif entered_code.strip().upper() != make_mail_passcode(clean_candidate):
                st.error("⚠️ Mã xác thực không khớp với email đã nhập! Hãy nhập đúng mã xác thực hiển thị cho email đó.")
            else:
                st.session_state["verified_mail_session"] = clean_candidate
                st.rerun()

        st.info("🔒 Khung chat nội bộ đang khóa cho đến khi bạn xác thực đúng email chia sẻ trang tính của mình.")
        return

    current_email = verified_email
    u_col1, u_col2, u_col3 = st.columns([2.4, 1.2, 1.0])
    with u_col1:
        role_badge = " (Quản lý trang)" if is_page_admin else ""
        st.success(f"✅ Đã xác thực email: **{current_email}**{role_badge}")
    with u_col2:
        sound_alert = st.toggle("🔊 Chuông & Banner báo tin", value=True)
    with u_col3:
        if st.button("🚪 Đổi email", use_container_width=True):
            st.session_state["verified_mail_session"] = None
            st.rerun()

    st.divider()
    left_col, right_col = st.columns([1.15, 1])

    with left_col:
        lc_h1, lc_h2 = st.columns([2.6, 1.4])
        with lc_h1:
            st.markdown("### 🗨️ Khung Chat Nội Bộ")
        with lc_h2:
            if st.button("✓ Đã đọc tất cả", key="mark_all_read_btn", use_container_width=True):
                mark_messages_as_read(current_email)
                st.rerun()
        mark_messages_as_read(current_email)
        render_team_chat(current_email, enable_sound_alert=sound_alert)

    with right_col:
        st.markdown("### 📝 Note Đề Xuất Update Phiên Bản Mới")
        st.caption("Ghi lại các tính năng, bộ lọc hoặc biểu đồ muốn bổ sung cho lần nâng cấp tới.")

        with st.form("camxi_update_note_form", clear_on_submit=True):
            n_title = st.text_input("Tên tính năng / Đề xuất nâng cấp *", placeholder="Ví dụ: Thêm biểu đồ theo dõi lượt tăng view theo từng ngày...")
            n_c1, n_c2 = st.columns(2)
            with n_c1:
                n_priority = st.selectbox("Mức độ ưu tiên", ["🔴 Cao (Cần gấp)", "🟡 Trung bình", "🟢 Thấp (Bổ sung sau)"])
            with n_c2:
                n_area = st.selectbox("Khu vực áp dụng", ["Bảng xếp hạng", "So sánh kênh nhà", "Biểu đồ & AI", "Giao diện / Khác"])
            n_detail = st.text_area("Mô tả chi tiết mong muốn", placeholder="Nêu rõ cách hiển thị hoặc bài toán cần giải quyết...", height=80)
            note_submitted = st.form_submit_button("➕ Lưu Đề Xuất Update", type="primary", use_container_width=True)

            if note_submitted:
                if not n_title.strip():
                    st.warning("Vui lòng nhập tên đề xuất nâng cấp!")
                else:
                    notes_list = load_json_data(NOTES_FILE, [])
                    notes_list.insert(0, {
                        "id": int(datetime.now().timestamp() * 1000),
                        "title": n_title.strip(),
                        "priority": n_priority,
                        "area": n_area,
                        "detail": n_detail.strip(),
                        "author": current_email,
                        "status": "⏳ Chờ duyệt",
                        "time": get_vn_time()
                    })
                    save_json_data(NOTES_FILE, notes_list)
                    st.success("Đã lưu ghi chú đề xuất update!")
                    st.rerun()

        notes_list = load_json_data(NOTES_FILE, [
            {
                "id": 1,
                "title": "Lưu cố định danh sách kênh đối thủ trên giao diện",
                "priority": "🟡 Trung bình",
                "area": "Giao diện / Khác",
                "detail": "Cho phép bấm nút lưu thẳng danh sách handle đối thủ mới thêm để lần sau mở app không phải gõ lại.",
                "author": "nphphuong1201@gmail.com",
                "status": "⏳ Chờ duyệt",
                "time": "Mẫu hệ thống"
            }
        ])

        if notes_list:
            notes_df = pd.DataFrame(notes_list)
            csv_bytes = notes_df.drop(columns=["id"], errors="ignore").to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📥 Tải Danh Sách Đề Xuất (.CSV)",
                data=csv_bytes,
                file_name="camxi_de_xuat_update.csv",
                mime="text/csv",
                use_container_width=True
            )

            st.markdown(f"**Danh sách đã ghi nhận ({len(notes_list)} đề xuất):**")
            notes_box = st.container(height=360, border=False)
            with notes_box:
                for idx, item in enumerate(notes_list):
                    with st.expander(f"{item['priority'].split()[0]} [{item['status']}] {item['title']} — ({item['author']})", expanded=(idx == 0)):
                        st.markdown(f"**Phân khu:** {item['area']} | **Ưu tiên:** {item['priority']} | **Lúc:** {item['time']}")
                        if item.get("detail"):
                            st.write(item["detail"])

                        act1, act2 = st.columns([2, 1])
                        with act1:
                            status_opts = ["⏳ Chờ duyệt", "🚧 Đang làm", "✅ Đã update"]
                            cur_idx = status_opts.index(item["status"]) if item["status"] in status_opts else 0
                            new_status = st.selectbox(
                                "Trạng thái",
                                status_opts,
                                index=cur_idx,
                                key=f"st_note_{item['id']}",
                                label_visibility="collapsed"
                            )
                            if new_status != item["status"]:
                                notes_list[idx]["status"] = new_status
                                save_json_data(NOTES_FILE, notes_list)
                                st.rerun()
                        with act2:
                            if st.button("🗑️ Xóa", key=f"del_note_{item['id']}", use_container_width=True):
                                notes_list.pop(idx)
                                save_json_data(NOTES_FILE, notes_list)
                                st.rerun()


with st.sidebar:
    st.markdown(f"""
    <div class="sidebar-logo-box">
        <img src="data:image/png;base64,{LOGO_B64}" width="115" style="border-radius: 50%; box-shadow: 0 4px 10px rgba(46,76,59,0.18);" />
        <div class="sidebar-brand-name">CAMXI MEDIA</div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("🔑 Cài đặt API Key", expanded=not bool(default_yt_key)):
        yt_key = st.text_input("YouTube API Key", value=default_yt_key, type="password")
        gemini_key = st.text_input("Gemini API Key (Tùy chọn)", value=default_gemini_key, type="password")

    saved_cfg = load_app_config()

    st.subheader("🏠 Kênh Của Tôi (So Sánh Benchmark)")
    default_my_channels = "\n".join(saved_cfg.get("my_channels", DEFAULT_MY_CHANNELS_LIST))
    my_channel_handles = st.text_area(
        "Link / Handle kênh nhà",
        value=default_my_channels,
        height=80,
        key="sidebar_my_channels"
    )

    st.subheader("1️⃣ Kênh Đối Thủ Theo Dõi")
    default_competitors = "\n".join(saved_cfg.get("competitor_channels", DEFAULT_COMPETITORS_LIST))
    competitor_handles = st.text_area(
        "Danh sách Handle kênh đối thủ (VN / TQ)",
        value=default_competitors,
        height=140,
        key="sidebar_competitor_channels"
    )

    st.subheader("2️⃣ Bộ Lọc Thị Trường Mỹ")
    niche_queries = st.text_input(
        "Từ khóa ngách",
        value=saved_cfg.get("niche_query", DEFAULT_NICHE_QUERY),
        key="sidebar_niche_query"
    )
    strict_origin = st.checkbox(
        "Chỉ lọc creator Việt Nam & Trung Quốc",
        value=bool(saved_cfg.get("strict_origin", True)),
        key="sidebar_strict_origin"
    )
    days_ago = st.slider(
        "Video đăng trong (ngày qua)",
        1, 30,
        int(saved_cfg.get("days_ago", 7)),
        key="sidebar_days_ago"
    )
    top_n = st.number_input(
        "Số lượng video xếp hạng",
        10, 50,
        int(saved_cfg.get("top_n", 50)),
        key="sidebar_top_n"
    )

    sb_col1, sb_col2 = st.columns([1.2, 1])
    with sb_col1:
        run_btn = st.button("🚀 Quét & Lưu", type="primary", use_container_width=True)
    with sb_col2:
        save_cfg_btn = st.button("💾 Lưu Kênh", use_container_width=True)

    if save_cfg_btn or run_btn:
        updated_cfg = load_app_config()
        updated_cfg["my_channels"] = parse_channel_lines(my_channel_handles)
        updated_cfg["competitor_channels"] = parse_channel_lines(competitor_handles)
        updated_cfg["niche_query"] = niche_queries.strip() or DEFAULT_NICHE_QUERY
        updated_cfg["strict_origin"] = bool(strict_origin)
        updated_cfg["days_ago"] = int(days_ago)
        updated_cfg["top_n"] = int(top_n)
        save_app_config(updated_cfg, "Update tracked YouTube channels & filters")
        if save_cfg_btn:
            st.success(
                f"✅ Đã lưu {len(updated_cfg['my_channels'])} kênh nhà & "
                f"{len(updated_cfg['competitor_channels'])} kênh đối thủ!"
            )

if run_btn:
    if not yt_key:
        st.error("⚠️ Vui lòng mở mục 'Cài đặt API Key' ở thanh bên trái và nhập YouTube API Key!")
    else:
        with st.spinner("Đang thu thập dữ liệu video kênh nhà & đối thủ từ thị trường Mỹ..."):
            try:
                youtube = build("youtube", "v3", developerKey=yt_key)
                cutoff_dt = datetime.now(timezone.utc) - timedelta(days=days_ago)
                published_after = cutoff_dt.isoformat()
                all_video_ids = set()

                my_lines = [line.strip() for line in my_channel_handles.splitlines() if line.strip()]
                my_channel_ids = []
                for mh in my_lines:
                    mcid = resolve_channel_id(youtube, mh)
                    if mcid:
                        my_channel_ids.append(mcid)
                        ch_info = youtube.channels().list(part="contentDetails", id=mcid).execute()
                        if ch_info.get("items"):
                            uploads_id = ch_info["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
                            pl_items = youtube.playlistItems().list(
                                part="snippet,contentDetails", playlistId=uploads_id, maxResults=15
                            ).execute()
                            for item in pl_items.get("items", []):
                                pub_dt = datetime.fromisoformat(item["snippet"]["publishedAt"].replace("Z", "+00:00"))
                                if pub_dt >= cutoff_dt:
                                    all_video_ids.add(item["contentDetails"]["videoId"])

                handles = [line.strip() for line in competitor_handles.splitlines() if line.strip()]
                seed_channel_ids = []
                for h in handles:
                    cid = resolve_channel_id(youtube, h)
                    if cid and cid not in my_channel_ids:
                        seed_channel_ids.append(cid)
                        ch_info = youtube.channels().list(part="contentDetails", id=cid).execute()
                        if ch_info.get("items"):
                            uploads_id = ch_info["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
                            pl_items = youtube.playlistItems().list(
                                part="snippet,contentDetails", playlistId=uploads_id, maxResults=15
                            ).execute()
                            for item in pl_items.get("items", []):
                                pub_dt = datetime.fromisoformat(item["snippet"]["publishedAt"].replace("Z", "+00:00"))
                                if pub_dt >= cutoff_dt:
                                    all_video_ids.add(item["contentDetails"]["videoId"])

                search_res = youtube.search().list(
                    part="id,snippet", q=niche_queries, type="video",
                    regionCode="US", relevanceLanguage="en",
                    publishedAfter=published_after, order="viewCount", maxResults=50
                ).execute()

                for item in search_res.get("items", []):
                    all_video_ids.add(item["id"]["videoId"])

                if not all_video_ids:
                    st.warning("Chưa tìm thấy video phù hợp. Hãy thử kéo thanh thời gian lên 14 hoặc 30 ngày.")
                else:
                    vid_list = list(all_video_ids)
                    video_details = []
                    for i in range(0, len(vid_list), 50):
                        v_res = youtube.videos().list(part="snippet,statistics", id=",".join(vid_list[i:i+50])).execute()
                        video_details.extend(v_res.get("items", []))

                    c_ids = list(set([v["snippet"]["channelId"] for v in video_details] + my_channel_ids))
                    channel_meta = {}
                    for i in range(0, len(c_ids), 50):
                        c_res = youtube.channels().list(part="snippet,statistics", id=",".join(c_ids[i:i+50])).execute()
                        for c in c_res.get("items", []):
                            is_mine = c["id"] in my_channel_ids
                            origin = "🍊 Kênh Nhà (Camxi)" if is_mine else detect_origin(c["snippet"])
                            if not origin and c["id"] in seed_channel_ids:
                                origin = "🇻🇳/🇨🇳 Kênh mẫu"
                            channel_meta[c["id"]] = {
                                "title": c["snippet"].get("title", ""),
                                "subs": max(int(c["statistics"].get("subscriberCount", 1)), 1),
                                "total_views": int(c["statistics"].get("viewCount", 0)),
                                "video_count": int(c["statistics"].get("videoCount", 0)),
                                "origin": origin,
                                "is_mine": is_mine
                            }

                    now_utc = datetime.now(timezone.utc)
                    rows = []
                    for v in video_details:
                        pub_dt = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
                        cid = v["snippet"]["channelId"]
                        meta = channel_meta.get(cid, {"subs": 1, "origin": None, "is_mine": False})
                        is_mine = meta["is_mine"]

                        if pub_dt < cutoff_dt:
                            continue
                        if not is_mine and not is_english_title(v["snippet"]["title"]):
                            continue

                        origin = meta["origin"]
                        if not origin:
                            vid_text = (v["snippet"]["title"] + " " + v["snippet"].get("description", "")).lower()
                            if any(m in vid_text for m in VN_MARKERS):
                                origin = "🇻🇳 Việt Nam"
                            elif any(m in vid_text for m in CN_MARKERS):
                                origin = "🇨🇳 Trung Quốc"
                        if strict_origin and not origin and not is_mine:
                            continue

                        views = int(v["statistics"].get("viewCount", 0))
                        likes = int(v["statistics"].get("likeCount", 0))
                        comments = int(v["statistics"].get("commentCount", 0))
                        subs = meta["subs"]
                        hours_live = max((now_utc - pub_dt).total_seconds() / 3600, 1)
                        title_str = v["snippet"]["title"]

                        rows.append({
                            "Video ID": v["id"],
                            "Phân loại": "🍊 Kênh Nhà" if is_mine else "⚔️ Đối thủ",
                            "Ảnh bìa": v["snippet"]["thumbnails"]["medium"]["url"],
                            "Tiêu đề Video": title_str,
                            "Nhóm Chủ Đề": classify_topic(title_str),
                            "Kênh": v["snippet"]["channelTitle"],
                            "Xuất xứ": origin if origin else "Khác",
                            "Subscribers": subs,
                            "Lượt xem": views,
                            "VPH (View/Giờ)": round(views / hours_live, 1),
                            "Đột phá (View/Sub)": round(views / subs, 2),
                            "Tương tác (%)": round(((likes + comments) / max(views, 1)) * 100, 2),
                            "Ngày đăng": v["snippet"]["publishedAt"][:10],
                            "Link": f"https://www.youtube.com/watch?v={v['id']}"
                        })

                    if rows:
                        full_df = pd.DataFrame(rows).sort_values(by="Lượt xem", ascending=False).reset_index(drop=True)
                        my_df = full_df[full_df["Phân loại"] == "🍊 Kênh Nhà"]
                        comp_df = full_df[full_df["Phân loại"] == "⚔️ Đối thủ"].head(int(top_n))
                        df = pd.concat([my_df, comp_df], ignore_index=True).sort_values(by="Lượt xem", ascending=False).reset_index(drop=True)
                        df.insert(0, "Top", df.index + 1)

                        st.session_state["market_df"] = df
                        st.session_state["channel_meta"] = channel_meta
                        st.session_state.pop("macro_result", None)
                        st.session_state.pop("raw_transcript", None)
                        st.session_state.pop("translated_transcript_vi", None)
                    else:
                        st.warning("Chưa có video nào đăng trong khoảng ngày đã chọn (kể cả kênh nhà & đối thủ). Hãy thử tăng số ngày lên 14 hoặc 30 ngày!")
            except Exception as e:
                st.error(f"Lỗi quét dữ liệu: {e}")

_active_chat_mail = (
    st.session_state.get("verified_mail_session")
    or st.session_state.get("login_mail_input", "").strip().lower()
)
_unread_cnt = get_unread_messages_count(_active_chat_mail)
_tab4_label = (
    f"💬 Thảo Luận Team & Đề Xuất Update ({_unread_cnt} mới)"
    if _unread_cnt > 0
    else "💬 Thảo Luận Team & Đề Xuất Update"
)

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Bảng Xếp Hạng Chung",
    "⚖️ So Sánh Kênh Nhà vs Đối Thủ",
    "📈 Biểu Đồ Chủ Đề & Kịch Bản",
    _tab4_label
])

if _unread_cnt > 0:
    components.html(
        f"""
        <script>
        (function() {{
            const count = {_unread_cnt};
            const doc = window.parent.document;
            const tabs = doc.querySelectorAll('button[data-baseweb="tab"]');
            if (tabs && tabs.length >= 4) {{
                const targetTab = tabs[3];
                let badge = targetTab.querySelector('.camxi-unread-badge');
                if (!badge) {{
                    badge = doc.createElement('span');
                    badge.className = 'camxi-unread-badge';
                    badge.style.cssText = [
                        'display:inline-flex',
                        'align-items:center',
                        'justify-content:center',
                        'min-width:20px',
                        'height:20px',
                        'padding:0 6px',
                        'margin-left:8px',
                        'border-radius:999px',
                        'background:#D92D20',
                        'color:#FFFFFF',
                        'font-size:11px',
                        'font-weight:800',
                        'line-height:1',
                        'box-shadow:0 2px 5px rgba(217,45,32,0.35)'
                    ].join(';');
                    targetTab.appendChild(badge);
                }}
                badge.textContent = count > 99 ? '99+' : String(count);
            }}
        }})();
        </script>
        """,
        height=0,
    )
else:
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            const tabs = doc.querySelectorAll('button[data-baseweb="tab"]');
            if (tabs && tabs.length >= 4) {
                const badge = tabs[3].querySelector('.camxi-unread-badge');
                if (badge) badge.remove();
            }
        })();
        </script>
        """,
        height=0,
    )

if "market_df" in st.session_state:
    df = st.session_state["market_df"]
    channel_meta = st.session_state.get("channel_meta", {})

    with tab1:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Tổng video quét được", f"{len(df)} video")
        c2.metric("Lượt xem trung bình", f"{int(df['Lượt xem'].mean()):,}")
        c3.metric("VPH cao nhất", f"{df['VPH (View/Giờ)'].max():,} /h")
        c4.metric("Hệ số đột phá cao nhất", f"{df['Đột phá (View/Sub)'].max()}x")

        col_f1, col_f2, col_f3 = st.columns([1.2, 1.5, 1])
        with col_f1:
            selected_type = st.selectbox(
                "🏷️ Lọc Kênh Nhà / Đối Thủ:",
                ["Tất cả", "🍊 Kênh Nhà", "⚔️ Đối thủ"]
            )
        with col_f2:
            selected_pillar = st.selectbox(
                "🎯 Lọc theo Nhóm Chủ Đề:",
                ["Tất cả chủ đề"] + sorted(df["Nhóm Chủ Đề"].unique().tolist())
            )
        with col_f3:
            selected_origin = st.selectbox(
                "🌏 Lọc theo Xuất xứ:",
                ["Tất cả"] + sorted(df["Xuất xứ"].unique().tolist())
            )

        view_df = df.copy()
        if selected_type != "Tất cả":
            view_df = view_df[view_df["Phân loại"] == selected_type]
        if selected_pillar != "Tất cả chủ đề":
            view_df = view_df[view_df["Nhóm Chủ Đề"] == selected_pillar]
        if selected_origin != "Tất cả":
            view_df = view_df[view_df["Xuất xứ"] == selected_origin]

        st.dataframe(
            view_df.drop(columns=["Video ID"]),
            column_config={
                "Ảnh bìa": st.column_config.ImageColumn("Thumbnail", width="medium"),
                "Link": st.column_config.LinkColumn("Mở YouTube", display_text="Xem ngay")
            },
            use_container_width=True,
            height=680
        )

    with tab2:
        st.subheader("⚖️ Đối Chiếu Hiệu Suất: Kênh Nhà (Camxi) vs Thị Trường Đối Thủ")
        my_vids = df[df["Phân loại"] == "🍊 Kênh Nhà"]
        comp_vids = df[df["Phân loại"] == "⚔️ Đối thủ"]

        comp_summary = []
        for k_name, grp in my_vids.groupby("Kênh"):
            comp_summary.append({
                "Nhóm So Sánh": f"🍊 {k_name}",
                "Subscribers": int(grp["Subscribers"].max()),
                "Số Video": len(grp),
                "View Trung Bình": int(grp["Lượt xem"].mean()),
                "View Cao Nhất": int(grp["Lượt xem"].max()),
                "VPH Trung Bình": round(grp["VPH (View/Giờ)"].mean(), 1),
                "Đột Phá TB (View/Sub)": round(grp["Đột phá (View/Sub)"].mean(), 2),
                "Tương Tác TB (%)": round(grp["Tương tác (%)"].mean(), 2)
            })

        if len(my_vids) > 0:
            comp_summary.append({
                "Nhóm So Sánh": "🍊 TỔNG HỢP KÊNH NHÀ",
                "Subscribers": int(my_vids.groupby("Kênh")["Subscribers"].max().sum()),
                "Số Video": len(my_vids),
                "View Trung Bình": int(my_vids["Lượt xem"].mean()),
                "View Cao Nhất": int(my_vids["Lượt xem"].max()),
                "VPH Trung Bình": round(my_vids["VPH (View/Giờ)"].mean(), 1),
                "Đột Phá TB (View/Sub)": round(my_vids["Đột phá (View/Sub)"].mean(), 2),
                "Tương Tác TB (%)": round(my_vids["Tương tác (%)"].mean(), 2)
            })

        if len(comp_vids) > 0:
            comp_summary.append({
                "Nhóm So Sánh": "⚔️ TRUNG BÌNH ĐỐI THỦ (VN/TQ)",
                "Subscribers": int(comp_vids.groupby("Kênh")["Subscribers"].max().mean()),
                "Số Video": len(comp_vids),
                "View Trung Bình": int(comp_vids["Lượt xem"].mean()),
                "View Cao Nhất": int(comp_vids["Lượt xem"].max()),
                "VPH Trung Bình": round(comp_vids["VPH (View/Giờ)"].mean(), 1),
                "Đột Phá TB (View/Sub)": round(comp_vids["Đột phá (View/Sub)"].mean(), 2),
                "Tương Tác TB (%)": round(comp_vids["Tương tác (%)"].mean(), 2)
            })

            top10_comp = comp_vids.head(10)
            comp_summary.append({
                "Nhóm So Sánh": "🏆 TOP 10 VIDEO ĐỐI THỦ",
                "Subscribers": int(top10_comp.groupby("Kênh")["Subscribers"].max().mean()),
                "Số Video": len(top10_comp),
                "View Trung Bình": int(top10_comp["Lượt xem"].mean()),
                "View Cao Nhất": int(top10_comp["Lượt xem"].max()),
                "VPH Trung Bình": round(top10_comp["VPH (View/Giờ)"].mean(), 1),
                "Đột Phá TB (View/Sub)": round(top10_comp["Đột phá (View/Sub)"].mean(), 2),
                "Tương Tác TB (%)": round(top10_comp["Tương tác (%)"].mean(), 2)
            })

        comp_df_summary = pd.DataFrame(comp_summary)

        if len(my_vids) > 0 and len(comp_vids) > 0:
            my_avg_v = my_vids["Lượt xem"].mean()
            comp_avg_v = comp_vids["Lượt xem"].mean()
            my_vph = my_vids["VPH (View/Giờ)"].mean()
            comp_vph = comp_vids["VPH (View/Giờ)"].mean()
            my_out = my_vids["Đột phá (View/Sub)"].mean()
            comp_out = comp_vids["Đột phá (View/Sub)"].mean()
            my_eng = my_vids["Tương tác (%)"].mean()
            comp_eng = comp_vids["Tương tác (%)"].mean()

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("View TB Kênh Nhà", f"{int(my_avg_v):,}", delta=f"{int(my_avg_v - comp_avg_v):,} vs Đối thủ")
            m2.metric("VPH TB Kênh Nhà", f"{my_vph:.1f} /h", delta=f"{my_vph - comp_vph:+.1f} /h vs Đối thủ")
            m3.metric("Hệ Số Đột Phá TB", f"{my_out:.2f}x", delta=f"{my_out - comp_out:+.2f}x vs Đối thủ")
            m4.metric("Tỷ Lệ Tương Tác TB", f"{my_eng:.2f}%", delta=f"{my_eng - comp_eng:+.2f}% vs Đối thủ")

        st.markdown("#### 📊 Biểu Đồ Trực Quan Hóa Kênh Nhà vs Đối Thủ")
        ch_col1, ch_col2 = st.columns(2)

        with ch_col1:
            if not comp_df_summary.empty:
                bar_view = alt.Chart(comp_df_summary).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6).encode(
                    x=alt.X("View Trung Bình:Q", title="Lượt xem trung bình / video"),
                    y=alt.Y("Nhóm So Sánh:N", sort="-x", title=""),
                    color=alt.Color(
                        "Nhóm So Sánh:N",
                        scale=alt.Scale(range=["#D2851E", "#E6A145", "#2E4C3B", "#52796F"]),
                        legend=None
                    ),
                    tooltip=["Nhóm So Sánh", "Subscribers", "View Trung Bình", "VPH Trung Bình", "Đột Phá TB (View/Sub)"]
                ).properties(title="So Sánh Lượt Xem Trung Bình / Video", height=260)
                st.altair_chart(bar_view, use_container_width=True)

        with ch_col2:
            if not comp_df_summary.empty:
                bar_vph = alt.Chart(comp_df_summary).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6).encode(
                    x=alt.X("VPH Trung Bình:Q", title="Tốc độ tăng trưởng VPH (View / Giờ)"),
                    y=alt.Y("Nhóm So Sánh:N", sort="-x", title=""),
                    color=alt.Color(
                        "Nhóm So Sánh:N",
                        scale=alt.Scale(range=["#D2851E", "#E6A145", "#2E4C3B", "#52796F"]),
                        legend=None
                    ),
                    tooltip=["Nhóm So Sánh", "VPH Trung Bình", "Đột Phá TB (View/Sub)", "Tương Tác TB (%)"]
                ).properties(title="So Sánh Tốc Độ Tăng Trưởng (VPH)", height=260)
                st.altair_chart(bar_vph, use_container_width=True)

        st.markdown("#### 🎯 Bản Đồ Tương Quan: Quy Mô Kênh (Subscribers) vs Lượt Xem & Độ Đột Phá")
        scatter_df = df[df["Lượt xem"] > 0].copy()
        if not scatter_df.empty:
            bubble_chart = alt.Chart(scatter_df).mark_circle(opacity=0.82, stroke="#FFFFFF", strokeWidth=1.2).encode(
                x=alt.X("Subscribers:Q", scale=alt.Scale(type="symlog"), title="Số lượng Subscribers (Thang Log)"),
                y=alt.Y("Lượt xem:Q", scale=alt.Scale(type="symlog"), title="Lượt xem Video (Thang Log)"),
                size=alt.Size("Đột phá (View/Sub):Q", scale=alt.Scale(range=[80, 900]), title="Đột phá (View/Sub)"),
                color=alt.Color(
                    "Phân loại:N",
                    scale=alt.Scale(domain=["🍊 Kênh Nhà", "⚔️ Đối thủ"], range=["#D2851E", "#2E4C3B"]),
                    title="Nhóm kênh"
                ),
                tooltip=["Kênh", "Phân loại", "Tiêu đề Video", "Nhóm Chủ Đề", "Subscribers", "Lượt xem", "VPH (View/Giờ)", "Đột phá (View/Sub)"]
            ).properties(height=360).interactive()
            st.altair_chart(bubble_chart, use_container_width=True)

        if not comp_df_summary.empty:
            with st.expander("📋 Xem bảng số liệu chi tiết đối chiếu", expanded=True):
                st.dataframe(comp_df_summary, use_container_width=True)

        st.divider()
        st.subheader("📹 Video Của Kênh Nhà Trong Kỳ")
        if len(my_vids) > 0:
            st.dataframe(
                my_vids.drop(columns=["Video ID", "Phân loại", "Xuất xứ"]),
                column_config={
                    "Ảnh bìa": st.column_config.ImageColumn("Thumbnail", width="medium"),
                    "Link": st.column_config.LinkColumn("Mở YouTube", display_text="Xem ngay")
                },
                use_container_width=True
            )
        else:
            st.warning("Hai kênh của bạn chưa có video nào đăng mới trong khoảng ngày đã chọn. Hãy thử kéo thanh trượt 'Video đăng trong (ngày qua)' lên 14 hoặc 30 ngày rồi bấm Quét lại!")

    with tab3:
        st.subheader("📏 1. Bảng Tiêu Chuẩn CTR Và % Xem Hết Theo Quy Luật Thuật Toán")
        st.caption(
            "Áp dụng chuẩn hóa cho định dạng video dài 30 – 40 phút thuộc nhóm "
            "Lifestyle / Silent Vlog / Home Living thị trường quốc tế"
        )

        ctr_benchmark_data = [
            {
                "Giai đoạn thuật toán & Quy mô Sub": "Giai đoạn 1: Khởi tạo (0 – 1.000 Sub)",
                "Độ rộng tệp hiển thị (Impressions Funnel)": "Tệp siêu hẹp (Core Interest): Chỉ phân phối cho người có lịch sử tìm kiếm/xem trùng khớp >85% với từ khóa video.",
                "Chỉ số CTR chuẩn đề xuất": "7.5% – 10.0%",
                "Tỷ lệ xem hết chuẩn (APV %)": "20% – 25%",
                "Thời lượng xem TB quy đổi (AVD)": "6 – 10 phút",
                "Cơ chế vận hành của thuật toán": "Lượt hiển thị thấp (dưới 10K) nhưng độ khớp cao nên CTR phải đạt ngưỡng cao để chứng minh tín hiệu giữ chân ban đầu."
            },
            {
                "Giai đoạn thuật toán & Quy mô Sub": "Giai đoạn 2: Mở rộng (1.000 – 10.000 Sub)",
                "Độ rộng tệp hiển thị (Impressions Funnel)": "Tệp đồng tâm lớp 1 (Adjacent Interest): Đẩy lên Trang chủ (Browse) cho nhóm khán giả thích các chủ đề liên quan (dọn dẹp, tối giản, châu Á).",
                "Chỉ số CTR chuẩn đề xuất": "6.0% – 7.5%",
                "Tỷ lệ xem hết chuẩn (APV %)": "25% – 30%",
                "Thời lượng xem TB quy đổi (AVD)": "8 – 12 phút",
                "Cơ chế vận hành của thuật toán": "Lượt hiển thị tăng 5–10 lần làm CTR giảm tự nhiên; thuật toán chuyển trọng tâm sang đo lường khả năng giữ chân người lạ."
            },
            {
                "Giai đoạn thuật toán & Quy mô Sub": "Giai đoạn 3: Bứt phá (10.000 – 50.000 Sub)",
                "Độ rộng tệp hiển thị (Impressions Funnel)": "Tệp đề xuất chéo (Suggested Graph): Gợi ý trực tiếp bên cạnh các video triệu view của các kênh lớn cùng ngách.",
                "Chỉ số CTR chuẩn đề xuất": "5.0% – 6.2%",
                "Tỷ lệ xem hết chuẩn (APV %)": "28% – 35%",
                "Thời lượng xem TB quy đổi (AVD)": "9 – 14 phút",
                "Cơ chế vận hành của thuật toán": "Khán giả đang xem video khác nên tỷ lệ nhấp giảm xuống, bù lại chất lượng phiên xem (AVD) phải cao để thắng các đối thủ cạnh tranh trực diện."
            },
            {
                "Giai đoạn thuật toán & Quy mô Sub": "Giai đoạn 4: Đại chúng (50.000 – 100.000+ Sub)",
                "Độ rộng tệp hiển thị (Impressions Funnel)": "Tệp phủ rộng (Broad Home Feed): Phân phối đại trà trên Trang chủ cho người dùng có hành vi xem video dài thư giãn.",
                "Chỉ số CTR chuẩn đề xuất": "4.0% – 5.2%",
                "Tỷ lệ xem hết chuẩn (APV %)": "30% – 38%+",
                "Thời lượng xem TB quy đổi (AVD)": "10 – 15+ phút",
                "Cơ chế vận hành của thuật toán": "Quy mô hiển thị hàng trăm nghìn đến hàng triệu lượt; thuật toán ưu tiên tối đa tổng số phút giữ chân trên mỗi lần hiển thị (CTR × AVD)."
            }
        ]

        benchmark_df = pd.DataFrame(ctr_benchmark_data)
        stage_filter = st.selectbox(
            "Lọc nhanh giai đoạn thuật toán:",
            ["Tất cả giai đoạn"] + benchmark_df["Giai đoạn thuật toán & Quy mô Sub"].tolist(),
            key="ctr_stage_filter"
        )
        display_bench_df = (
            benchmark_df if stage_filter == "Tất cả giai đoạn"
            else benchmark_df[benchmark_df["Giai đoạn thuật toán & Quy mô Sub"] == stage_filter]
        )
        st.dataframe(display_bench_df, use_container_width=True, hide_index=True)

        with st.expander("🧮 Máy tính nhanh chỉ số giữ chân quy đổi (CTR × AVD)", expanded=False):
            calc_c1, calc_c2, calc_c3 = st.columns(3)
            with calc_c1:
                ctr_input = st.number_input("CTR thực tế (%)", min_value=0.0, max_value=100.0, value=6.5, step=0.1, key="calc_ctr")
            with calc_c2:
                avd_input = st.number_input("AVD trung bình (phút)", min_value=0.0, max_value=120.0, value=10.5, step=0.5, key="calc_avd")
            with calc_c3:
                score_ctr_avd = round(ctr_input * avd_input, 2)
                st.metric("Điểm CTR × AVD", f"{score_ctr_avd} %·phút")

        st.divider()
        st.subheader("2️⃣ Biểu Đồ Phân Cụm Chủ Đề & Thị Phần Xuất Xứ")
        cluster_df = (
            df.groupby("Nhóm Chủ Đề", as_index=False)
            .agg(
                Số_Video=("Video ID", "count"),
                Tổng_Lượt_Xem=("Lượt xem", "sum"),
                View_Trung_Bình=("Lượt xem", "mean"),
                Đột_Phá_TB=("Đột phá (View/Sub)", "mean"),
                VPH_Cao_Nhất=("VPH (View/Giờ)", "max")
            )
            .sort_values(by="Tổng_Lượt_Xem", ascending=False)
        )
        cluster_df["View_Trung_Bình"] = cluster_df["View_Trung_Bình"].round(0).astype(int)
        cluster_df["Đột_Phá_TB"] = cluster_df["Đột_Phá_TB"].round(2)

        t_col1, t_col2 = st.columns([1.4, 1])
        with t_col1:
            topic_bar = alt.Chart(cluster_df).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6, color="#D2851E").encode(
                x=alt.X("Tổng_Lượt_Xem:Q", title="Tổng lượt xem toàn nhóm chủ đề"),
                y=alt.Y("Nhóm Chủ Đề:N", sort="-x", title=""),
                tooltip=["Nhóm Chủ Đề", "Số_Video", "Tổng_Lượt_Xem", "View_Trung_Bình", "Đột_Phá_TB", "VPH_Cao_Nhất"]
            ).properties(title="Tổng Lượt Xem Theo Từng Nhóm Chủ Đề", height=300)
            st.altair_chart(topic_bar, use_container_width=True)

        with t_col2:
            origin_df = (
                df.groupby("Xuất xứ", as_index=False)
                .agg(Tổng_View=("Lượt xem", "sum"), Số_Video=("Video ID", "count"), Đột_Phá_TB=("Đột phá (View/Sub)", "mean"))
            )
            origin_df["Đột_Phá_TB"] = origin_df["Đột_Phá_TB"].round(2)
            donut_chart = alt.Chart(origin_df).mark_arc(innerRadius=55, outerRadius=105).encode(
                theta=alt.Theta("Tổng_View:Q"),
                color=alt.Color(
                    "Xuất xứ:N",
                    scale=alt.Scale(range=["#D2851E", "#2E4C3B", "#E6A145", "#84A98C", "#B86B11"]),
                    title="Xuất xứ"
                ),
                tooltip=["Xuất xứ", "Số_Video", "Tổng_View", "Đột_Phá_TB"]
            ).properties(title="Tỷ Trọng Lượt Xem Theo Xuất Xứ", height=300)
            st.altair_chart(donut_chart, use_container_width=True)

        outlier_bar = alt.Chart(cluster_df).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6, color="#2E4C3B").encode(
            x=alt.X("Đột_Phá_TB:Q", title="Hệ số đột phá trung bình (View / Sub)"),
            y=alt.Y("Nhóm Chủ Đề:N", sort="-x", title=""),
            tooltip=["Nhóm Chủ Đề", "Đột_Phá_TB", "View_Trung_Bình", "Số_Video"]
        ).properties(title="Mức Độ Bùng Nổ Đề Xuất (Hệ Số View/Sub Trung Bình Theo Chủ Đề)", height=260)
        st.altair_chart(outlier_bar, use_container_width=True)

        with st.expander("📋 Bảng số liệu tổng hợp theo nhóm chủ đề", expanded=False):
            st.dataframe(cluster_df, use_container_width=True)

        prices, sizes = extract_hooks(df)
        col_a, col_b = st.columns(2)
        with col_a:
            st.info("💰 **Con số chi phí hút view trong tiêu đề:** " + (", ".join([f"{k} ({v} vid)" for k, v in prices]) if prices else "Không có số tiền cụ thể"))
        with col_b:
            st.info("📐 **Diện tích phòng xuất hiện nhiều:** " + (", ".join([f"{k} ({v} vid)" for k, v in sizes]) if sizes else "Không ghi diện tích cụ thể"))

        if gemini_key:
            if st.button("✨ Nhờ Gemini AI Gợi Ý 5 Tiêu Đề Tiếng Anh Cho Kênh"):
                with st.spinner("Đang kết nối Gemini AI..."):
                    titles_summary = "\n".join([
                        f"- {r['Tiêu đề Video']} | Views: {r['Lượt xem']:,} | Đột phá: {r['Đột phá (View/Sub)']}x"
                        for _, r in df.head(15).iterrows()
                    ])
                    prompt_macro = (
                        "Dựa trên danh sách video YouTube ngách sống độc lập / cải tạo căn hộ nhỏ sau đây:\n"
                        + titles_summary +
                        "\n\nHãy viết bằng tiếng Việt ngắn gọn: (1) 3 insight đắt giá nhất từ tiêu đề và (2) 5 tiêu đề tiếng Anh kèm dịch tiếng Việt tối ưu cho kênh Chuc Nguyen's Little Life và An Thu's Diary."
                    )
                    st.session_state["macro_result"] = ask_gemini(gemini_key, prompt_macro)

            if "macro_result" in st.session_state:
                st.markdown(st.session_state["macro_result"])

        st.divider()
        st.subheader("3️⃣ Bản Chép Lời YouTube (Transcript), Bản Dịch Tiếng Việt & Bình Luận")

        video_options = {
            f"Top {r['Top']} [{r['Phân loại']}]: {r['Tiêu đề Video']} ({r['Lượt xem']:,} views)": r["Video ID"]
            for _, r in df.iterrows()
        }
        selected_label = st.selectbox("Chọn 1 video muốn xem bản chép lời, bản dịch & bình luận:", list(video_options.keys()))
        selected_vid_id = video_options[selected_label]

        if st.button("🔍 Tải Bản Chép Lời, Dịch Tiếng Việt & Top 25 Bình Luận"):
            with st.spinner("Đang kéo bản chép lời YouTube, dịch tiếng Việt và tải bình luận..."):
                raw_tr = fetch_youtube_transcript_with_timestamps(selected_vid_id)
                if raw_tr:
                    transcript_text = raw_tr[:18000]
                    translated_vi_text = translate_transcript_to_vi(transcript_text, gemini_api_key=gemini_key)
                else:
                    transcript_text = "(YouTube không trả về bản chép lời cho video này hoặc đang chặn truy cập phụ đề từ máy chủ)."
                    translated_vi_text = "(Không có bản chép lời để dịch sang tiếng Việt)."

                comments_list = []
                if yt_key:
                    try:
                        youtube = build("youtube", "v3", developerKey=yt_key)
                        c_res = youtube.commentThreads().list(
                            part="snippet", videoId=selected_vid_id,
                            order="relevance", maxResults=25
                        ).execute()
                        comments_list = [
                            item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
                            for item in c_res.get("items", [])
                        ]
                    except Exception:
                        comments_list = ["(Video tắt bình luận hoặc không tải được bình luận)."]
                else:
                    comments_list = ["(Chưa nhập YouTube API Key để tải bình luận)."]

                st.session_state["raw_transcript"] = transcript_text
                st.session_state["translated_transcript_vi"] = translated_vi_text
                st.session_state["raw_comments"] = comments_list

        if "raw_transcript" in st.session_state:
            tr_col1, tr_col2 = st.columns(2)
            with tr_col1:
                with st.expander("📄 Bản chép lời gốc của YouTube (Transcript)", expanded=True):
                    st.text(st.session_state["raw_transcript"])
            with tr_col2:
                with st.expander("🇻🇳 Bản dịch tiếng Việt", expanded=True):
                    st.text(st.session_state.get("translated_transcript_vi", ""))

            with st.expander("💬 Top bình luận nổi bật từ khán giả", expanded=True):
                for idx, cmt in enumerate(st.session_state["raw_comments"], 1):
                    st.markdown(f"**{idx}.** {cmt}")

else:
    with tab1:
        st.info("👈 Hãy bấm nút **'🚀 Quét & Lưu'** ở thanh bên trái để bắt đầu tổng hợp, vẽ biểu đồ và đối chiếu chỉ số kênh nhà với thị trường!")
    with tab2:
        st.info("👈 Hãy bấm nút **'🚀 Quét & Lưu'** ở thanh bên trái để xem bảng & biểu đồ đối chiếu Kênh Nhà vs Đối Thủ!")
    with tab3:
        st.info("👈 Hãy bấm nút **'🚀 Quét & Lưu'** ở thanh bên trái để xem bảng chuẩn CTR, biểu đồ phân cụm chủ đề và bản chép lời!")

with tab4:
    render_team_workspace()
