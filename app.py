import streamlit as st
import pandas as pd
import re
import json
import urllib.request
from datetime import datetime, timedelta, timezone
import google.generativeai as genai
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
import yt_dlp

# ==========================================
# CẤU HÌNH TRANG WEB (CAMXI MEDIA)
# ==========================================
st.set_page_config(
    page_title="CAMXI Media - YouTube Market Intelligence",
    page_icon="🎬",
    layout="wide"
)

# ==========================================
# HÀM HỖ TRỢ XỬ LÝ YOUTUBE & GEMINI
# ==========================================
def extract_channel_id(youtube, handle_or_url):
    """Lấy Channel ID từ URL hoặc @handle."""
    text = handle_or_url.strip()
    if not text:
        return None
    
    # Trích xuất handle nếu là URL
    handle_match = re.search(r'(@[\w\.-]+)', text)
    if handle_match:
        handle = handle_match.group(1)
        try:
            res = youtube.channels().list(part="id,snippet", forHandle=handle).execute()
            if res.get("items"):
                return res["items"][0]["id"], res["items"][0]["snippet"]["title"]
        except Exception:
            pass

    # Trích xuất ID trực tiếp nếu là URL /channel/UC...
    id_match = re.search(r'channel/(UC[\w-]+)', text)
    if id_match:
        cid = id_match.group(1)
        try:
            res = youtube.channels().list(part="id,snippet", id=cid).execute()
            if res.get("items"):
                return cid, res["items"][0]["snippet"]["title"]
        except Exception:
            pass

    # Tìm kiếm dự phòng
    try:
        search_res = youtube.search().list(part="snippet", q=text, type="channel", maxResults=1).execute()
        if search_res.get("items"):
            item = search_res["items"][0]
            return item["snippet"]["channelId"], item["snippet"]["title"]
    except Exception:
        pass
    return None

def parse_duration_seconds(iso_duration):
    """Chuyển đổi ISO 8601 duration (PT15M33S) sang giây."""
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso_duration)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds

def get_channel_videos(youtube, channel_id, channel_name, role_label, days_ago, max_results=50):
    """Lấy danh sách video của kênh trong khoảng ngày chỉ định."""
    videos = []
    published_after = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    try:
        # Lấy uploads playlist ID
        ch_res = youtube.channels().list(part="contentDetails", id=channel_id).execute()
        if not ch_res.get("items"):
            return videos
        uploads_id = ch_res["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

        pl_res = youtube.playlistItems().list(
            part="snippet,contentDetails",
            playlistId=uploads_id,
            maxResults=min(max_results, 50)
        ).execute()

        video_ids = []
        for item in pl_res.get("items", []):
            pub_str = item["contentDetails"].get("videoPublishedAt") or item["snippet"].get("publishedAt")
            if pub_str and pub_str >= published_after:
                video_ids.append(item["contentDetails"]["videoId"])

        if not video_ids:
            return videos

        vid_res = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(video_ids)
        ).execute()

        for v in vid_res.get("items", []):
            duration_sec = parse_duration_seconds(v["contentDetails"].get("duration", ""))
            # Bỏ qua Shorts dưới 60 giây nếu cần tập trung video dài
            if duration_sec < 60:
                continue
            stats = v.get("statistics", {})
            videos.append({
                "video_id": v["id"],
                "role": role_label,
                "channel": channel_name,
                "title": v["snippet"]["title"],
                "published_at": v["snippet"]["publishedAt"][:10],
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
                "url": f"https://www.youtube.com/watch?v={v['id']}"
            })
    except Exception as e:
        st.warning(f"Lỗi khi quét kênh {channel_name}: {e}")
    return videos

def search_us_niche_videos(youtube, query, days_ago, max_results=50):
    """Quét video ngách trên thị trường Mỹ."""
    videos = []
    published_after = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    try:
        search_res = youtube.search().list(
            part="snippet",
            q=query,
            type="video",
            order="viewCount",
            regionCode="US",
            relevanceLanguage="en",
            publishedAfter=published_after,
            maxResults=min(max_results, 50)
        ).execute()

        video_ids = [item["id"]["videoId"] for item in search_res.get("items", [])]
        if not video_ids:
            return videos

        vid_res = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(video_ids)
        ).execute()

        for v in vid_res.get("items", []):
            duration_sec = parse_duration_seconds(v["contentDetails"].get("duration", ""))
            if duration_sec < 60:
                continue
            stats = v.get("statistics", {})
            videos.append({
                "video_id": v["id"],
                "role": "🌐 Thị trường Mỹ",
                "channel": v["snippet"]["channelTitle"],
                "title": v["snippet"]["title"],
                "published_at": v["snippet"]["publishedAt"][:10],
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
                "url": f"https://www.youtube.com/watch?v={v['id']}"
            })
    except Exception as e:
        st.warning(f"Lỗi khi quét từ khóa ngách: {e}")
    return videos

def get_youtube_transcript_robust(video_id):
    """
    Trích xuất bản chép lời YouTube (Transcript) đa tầng:
    Lớp 1: youtube_transcript_api (lấy cả phụ đề thủ công lẫn tự động tạo)
    Lớp 2: yt-dlp (giả lập trình duyệt để vượt lỗi chặn IP của Streamlit Cloud)
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    # --- LỚP 1: youtube_transcript_api ---
    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        try:
            transcript = transcript_list.find_transcript(['en', 'en-US', 'en-GB', 'vi', 'zh-Hans', 'zh-Hant'])
        except Exception:
            transcript = next(iter(transcript_list))
            
        data = transcript.fetch()
        formatted_lines = []
        for item in data:
            mins = int(item['start'] // 60)
            secs = int(item['start'] % 60)
            text = item['text'].replace('
', ' ')
            formatted_lines.append(f"[{mins:02d}:{secs:02d}] {text}")
        if formatted_lines:
            return "
".join(formatted_lines)
    except Exception:
        pass

    # --- LỚP 2: Dự phòng bằng yt-dlp ---
    try:
        ydl_opts = {
            'skip_download': True,
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['en', 'en-US', 'vi', 'zh-Hans', 'zh'],
            'quiet': True,
            'no_warnings': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            subtitles = info.get('subtitles') or {}
            auto_captions = info.get('automatic_captions') or {}
            all_subs = {**auto_captions, **subtitles}
            
            for lang in ['en', 'en-US', 'vi', 'zh-Hans', 'zh']:
                if lang in all_subs:
                    for fmt in all_subs[lang]:
                        if fmt.get('ext') == 'json3':
                            req = urllib.request.urlopen(fmt['url'])
                            sub_json = json.loads(req.read().decode('utf-8'))
                            lines = []
                            for event in sub_json.get('events', []):
                                if 'segs' in event:
                                    start_ms = event.get('tStartMs', 0)
                                    mins = int((start_ms // 1000) // 60)
                                    secs = int((start_ms // 1000) % 60)
                                    seg_text = "".join([s.get('utf8', '') for s in event['segs']]).strip().replace('
', ' ')
                                    if seg_text:
                                        lines.append(f"[{mins:02d}:{secs:02d}] {seg_text}")
                            if lines:
                                return "
".join(lines)
    except Exception:
        pass

    return None

def get_top_comments(youtube, video_id, max_results=25):
    """Lấy Top bình luận nổi bật của video."""
    try:
        res = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            order="relevance",
            textFormat="plainText",
            maxResults=max_results
        ).execute()
        comments = []
        for idx, item in enumerate(res.get("items", []), 1):
            snippet = item["snippet"]["topLevelComment"]["snippet"]
            author = snippet.get("authorDisplayName", "Khán giả")
            text = snippet.get("textDisplay", "").replace("
", " ")
            likes = snippet.get("likeCount", 0)
            comments.append(f"{idx}. [{author} - 👍 {likes}]: {text}")
        return "

".join(comments)
    except Exception as e:
        return f"Không thể tải bình luận (Video tắt bình luận hoặc lỗi API: {e})"

def translate_to_vietnamese(text, api_key, content_type="transcript"):
    """Dịch Transcript hoặc Bình luận sang tiếng Việt bằng Gemini."""
    if not api_key:
        return "⚠️ Vui lòng nhập Gemini API Key ở thanh bên trái (🔑 Cài đặt API Key) để tự động dịch sang tiếng Việt."
    if not text:
        return ""
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        
        if content_type == "transcript":
            prompt = (
                "Hãy dịch toàn bộ bản chép lời (transcript) video YouTube dưới đây sang tiếng Việt tự nhiên, mượt mà, sát nghĩa gốc. "
                "Giữ nguyên các mốc thời gian [MM:SS] ở đầu mỗi dòng, không thêm lời bình luận hay mở đầu thừa:

"
                f"{text}"
            )
        else:
            prompt = (
                "Hãy dịch danh sách bình luận của khán giả dưới đây sang tiếng Việt tự nhiên, giữ nguyên số thứ tự và tên tác giả từng bình luận:

"
                f"{text}"
            )
            
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"❌ Lỗi khi dịch bằng Gemini: {str(e)}"

def analyze_title_patterns(df):
    """Phân tích pattern từ khóa/con số trong tiêu đề."""
    insights = []
    if df.empty:
        return insights
    
    # Pattern con số chi phí ($...)
    cost_matches = df['title'].str.findall(r'\$\d+')
    all_costs = [c for sublist in cost_matches for c in sublist]
    if all_costs:
        top_cost = pd.Series(all_costs).value_counts().head(2)
        cost_str = ", ".join([f"{k} ({v} vid)" for k, v in top_cost.items()])
        insights.append(f"💰 Con số chi phí hút view trong tiêu đề: {cost_str}")

    # Pattern diện tích phòng (m² / sqm / sq ft)
    area_matches = df['title'].str.findall(r'\d+\s?(?:m²|m2|sqm|sq\s?ft)', flags=re.IGNORECASE)
    all_areas = [a for sublist in area_matches for a in sublist]
    if all_areas:
        top_area = pd.Series(all_areas).value_counts().head(2)
        area_str = ", ".join([f"{k} ({v} vid)" for k, v in top_area.items()])
        insights.append(f"📐 Diện tích phòng xuất hiện nhiều: {area_str}")

    return insights

# ==========================================
# KHỞI TẠO SESSION STATE
# ==========================================
if 'videos_df' not in st.session_state:
    st.session_state['videos_df'] = pd.DataFrame()
if 'saved_my_channels' not in st.session_state:
    st.session_state['saved_my_channels'] = "https://www.youtube.com/@ChucNguyenLittleLife
https://www.youtube.com/@AnThusDiary"
if 'saved_competitors' not in st.session_state:
    st.session_state['saved_competitors'] = "@VyDailyVlog
@LinhsTinyHome
@BongDailyLife
@HanaLivingAlone
@YunDailyLifeinChina"

# ==========================================
# SIDEBAR: CẤU HÌNH & BỘ LỌC
# ==========================================
with st.sidebar:
    with st.expander("🔑 Cài đặt API Key", expanded=False):
        youtube_api_key = st.text_input("YouTube Data API v3 Key", type="password", key="yt_api_key")
        gemini_api_key = st.text_input("Gemini API Key", type="password", key="gemini_api_key")

    st.markdown("### 🏠 Kênh Của Tôi (So Sánh Benchmark)")
    my_channels_input = st.text_area(
        "Link/Handle kênh nhà",
        value=st.session_state['saved_my_channels'],
        height=85
    )

    st.markdown("### 1️⃣ Kênh Đối Thủ Theo Dõi")
    competitors_input = st.text_area(
        "Danh sách Handle kênh đối thủ (VN / TQ)",
        value=st.session_state['saved_competitors'],
        height=130
    )

    st.markdown("### 2️⃣ Bộ Lọc Thị Trường Mỹ")
    niche_keywords = st.text_input(
        "Từ khóa ngách",
        value='("tiny apartment" | "budget makeover" | "living alone in vietnam")'
    )
    only_vn_cn = st.checkbox("Chỉ lọc creator Việt Nam & Trung Quốc", value=True)
    days_filter = st.slider("Video đăng trong (ngày qua)", min_value=1, max_value=60, value=7)
    max_videos = st.number_input("Số lượng video xếp hạng", min_value=10, max_value=100, value=50, step=10)

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        scan_clicked = st.button("🔎 Quét & Lưu", type="primary", use_container_width=True)
    with col_btn2:
        if st.button("💾 Lưu Kênh", use_container_width=True):
            st.session_state['saved_my_channels'] = my_channels_input
            st.session_state['saved_competitors'] = competitors_input
            st.success("Đã lưu danh sách kênh!")

# ==========================================
# XỬ LÝ QUÉT DỮ LIỆU KHI BẤM NÚT
# ==========================================
if scan_clicked:
    if not youtube_api_key:
        st.error("⚠️ Vui lòng mở mục '🔑 Cài đặt API Key' ở thanh bên trái và nhập YouTube Data API Key trước khi quét!")
    else:
        with st.spinner("Đang quét dữ liệu từ YouTube..."):
            yt = build("youtube", "v3", developerKey=youtube_api_key)
            all_videos = []

            # 1. Quét kênh nhà
            for line in my_channels_input.strip().splitlines():
                info = extract_channel_id(yt, line)
                if info:
                    cid, cname = info
                    all_videos.extend(get_channel_videos(yt, cid, cname, "🏠 Kênh nhà", days_filter, max_videos))

            # 2. Quét kênh đối thủ
            for line in competitors_input.strip().splitlines():
                info = extract_channel_id(yt, line)
                if info:
                    cid, cname = info
                    all_videos.extend(get_channel_videos(yt, cid, cname, "⚔️ Đối thủ", days_filter, max_videos))

            # 3. Quét thị trường Mỹ nếu không tick chỉ lọc VN/TQ hoặc bổ sung thêm
            if not only_vn_cn and niche_keywords.strip():
                all_videos.extend(search_us_niche_videos(yt, niche_keywords, days_filter, max_videos))

            if all_videos:
                df = pd.DataFrame(all_videos).drop_duplicates(subset=["video_id"])
                df = df.sort_values(by="views", ascending=False).head(int(max_videos)).reset_index(drop=True)
                st.session_state['videos_df'] = df
                st.success(f"✅ Đã quét xong {len(df)} video nổi bật!")
            else:
                st.warning("Không tìm thấy video nào phù hợp trong khoảng thời gian đã chọn.")

# ==========================================
# MÀN HÌNH CHÍNH: PHÂN TÍCH & TRÍCH XUẤT
# ==========================================
df_videos = st.session_state['videos_df']

# --- PHẦN 1: INSIGHT TIÊU ĐỀ & BẢNG XẾP HẠNG ---
if not df_videos.empty:
    insights = analyze_title_patterns(df_videos)
    if insights:
        cols_ins = st.columns(len(insights))
        for idx, ins in enumerate(insights):
            cols_ins[idx].info(ins)

    if st.button("✨ Nhờ Gemini AI Gợi Ý 5 Tiêu Đề Tiếng Anh Cho Kênh"):
        if not gemini_api_key:
            st.warning("⚠️ Vui lòng nhập Gemini API Key ở thanh bên trái.")
        else:
            with st.spinner("Gemini đang phân tích top tiêu đề và đề xuất..."):
                genai.configure(api_key=gemini_api_key)
                model = genai.GenerativeModel("gemini-2.5-flash")
                top_titles = "
".join(df_videos['title'].head(15).tolist())
                prompt = (
                    "Dựa trên danh sách tiêu đề video lifestyle/living alone đang đạt nhiều lượt xem dưới đây, "
                    "hãy đề xuất 5 tiêu đề tiếng Anh hấp dẫn (kèm bản dịch tiếng Việt) tối ưu CTR cho khán giả Mỹ:

"
                    f"{top_titles}"
                )
                res = model.generate_content(prompt)
                st.markdown(res.text)

    with st.expander("📊 Bảng Xếp Hạng Video Nổi Bật", expanded=False):
        st.dataframe(
            df_videos[["role", "channel", "title", "views", "likes", "comments", "published_at", "url"]],
            use_container_width=True
        )

st.markdown("---")

# --- PHẦN 2: TRÍCH XUẤT PHỤ ĐỀ (YOUTUBE TRANSCRIPT) & BÌNH LUẬN SONG NGỮ ---
st.subheader("2️⃣ Trích Xuất Phụ Đề & Bình Luận Khán Giả Mỹ Từng Video")

selected_video_id = None
if not df_videos.empty:
    video_options = {
        f"Top {i+1} [{row['role']}]: {row['title']} ({row['views']:,} views)": row['video_id']
        for i, row in df_videos.iterrows()
    }
    selected_label = st.selectbox("Chọn 1 video muốn xem kịch bản & bình luận:", list(video_options.keys()))
    selected_video_id = video_options[selected_label]
else:
    manual_url = st.text_input("Hoặc dán trực tiếp Link / ID video YouTube bất kỳ để trích xuất:")
    if manual_url:
        vid_match = re.search(r'(?:v=|youtu\.be/|shorts/)([\w-]{11})', manual_url)
        selected_video_id = vid_match.group(1) if vid_match else manual_url.strip()

if st.button("🔍 Tải Phụ Đề & Top 25 Bình Luận"):
    if not selected_video_id:
        st.warning("⚠️ Vui lòng quét danh sách video hoặc dán link video YouTube trước.")
    else:
        with st.spinner("Đang trích xuất bản chép lời YouTube và dịch sang tiếng Việt..."):
            # 1. Trích xuất bản chép lời YouTube
            transcript_en = get_youtube_transcript_robust(selected_video_id)
            st.session_state['transcript_en'] = transcript_en
            
            if transcript_en:
                st.session_state['transcript_vi'] = translate_to_vietnamese(
                    transcript_en, gemini_api_key, content_type="transcript"
                )
            else:
                st.session_state['transcript_vi'] = None

            # 2. Trích xuất Top 25 bình luận (nếu có YouTube API Key)
            if youtube_api_key:
                yt = build("youtube", "v3", developerKey=youtube_api_key)
                comments_en = get_top_comments(yt, selected_video_id, max_results=25)
                st.session_state['comments_en'] = comments_en
                if comments_en and not comments_en.startswith("Không thể tải"):
                    st.session_state['comments_vi'] = translate_to_vietnamese(
                        comments_en, gemini_api_key, content_type="comments"
                    )
                else:
                    st.session_state['comments_vi'] = None

# Hiển thị Toàn văn phụ đề video (Bản gốc YouTube + Bản dịch tiếng Việt)
with st.expander("📄 Toàn văn phụ đề video (Transcript & Bản dịch tiếng Việt)", expanded=True):
    if st.session_state.get('transcript_en'):
        col_tr_en, col_tr_vi = st.columns(2)
        with col_tr_en:
            st.markdown("**🇺🇸 Bản chép lời gốc (YouTube Transcript)**")
            st.text_area(
                label="Bản chép lời gốc",
                value=st.session_state['transcript_en'],
                height=380,
                label_visibility="collapsed"
            )
        with col_tr_vi:
            st.markdown("**🇻🇳 Bản dịch tiếng Việt**")
            st.text_area(
                label="Bản dịch tiếng Việt",
                value=st.session_state.get('transcript_vi', ''),
                height=380,
                label_visibility="collapsed"
            )
    else:
        st.write("(Video này chưa tải phụ đề hoặc không bật phụ đề thoại / Vlog ASMR không lời).")
        with st.popover("📋 Dán thủ công bản chép lời từ YouTube để dịch nhanh"):
            pasted_transcript = st.text_area("Dán đoạn chép lời copy từ YouTube vào đây:", height=200)
            if st.button("Dịch sang tiếng Việt") and pasted_transcript.strip():
                with st.spinner("Đang dịch sang tiếng Việt..."):
                    st.session_state['transcript_en'] = pasted_transcript.strip()
                    st.session_state['transcript_vi'] = translate_to_vietnamese(
                        pasted_transcript.strip(), gemini_api_key, content_type="transcript"
                    )
                    st.rerun()

# Hiển thị Top bình luận nổi bật (Bản gốc + Bản dịch tiếng Việt)
with st.expander("💬 Top bình luận nổi bật từ khán giả (Kèm bản dịch tiếng Việt)", expanded=True):
    if st.session_state.get('comments_en'):
        if st.session_state.get('comments_vi'):
            col_cm_en, col_cm_vi = st.columns(2)
            with col_cm_en:
                st.markdown("**🇺🇸 Bình luận gốc**")
                st.text_area(
                    label="Bình luận gốc",
                    value=st.session_state['comments_en'],
                    height=350,
                    label_visibility="collapsed"
                )
            with col_cm_vi:
                st.markdown("**🇻🇳 Bản dịch tiếng Việt**")
                st.text_area(
                    label="Bình luận tiếng Việt",
                    value=st.session_state['comments_vi'],
                    height=350,
                    label_visibility="collapsed"
                )
        else:
            st.write(st.session_state['comments_en'])
    else:
        st.write("(Chưa có dữ liệu bình luận).")
