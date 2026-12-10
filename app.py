import re
import json
import hashlib
from datetime import datetime

import streamlit as st

# ============================================================
# LinkedIn Post Agent - Local Demo Version
# No external AI/API credentials are required.
# ============================================================

st.set_page_config(
    page_title="LinkedIn Post Agent",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------- Styling -------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #f5f8fc; }
    [data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e7edf5; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #526174; }
    .hero {
        background: linear-gradient(120deg, #0a66c2 0%, #174b88 100%);
        padding: 28px 32px; border-radius: 18px; color: white; margin-bottom: 22px;
        box-shadow: 0 12px 28px rgba(10,102,194,.14);
    }
    .hero h1 { color: white; font-size: 30px; margin: 0 0 6px 0; font-weight: 800; }
    .hero p { color: #e5f1ff; margin: 0; font-size: 14px; }
    .eyebrow { color: #0a66c2; font-size: 12px; font-weight: 800; letter-spacing: 1.4px; text-transform: uppercase; }
    .section-title { color: #14283f; font-size: 22px; font-weight: 800; margin: 2px 0 5px 0; }
    .muted { color: #718096; font-size: 13px; }
    .metric-card {
        background: white; border: 1px solid #e7edf5; border-radius: 14px;
        padding: 18px; min-height: 105px;
    }
    .metric-label { color: #738196; font-size: 12px; font-weight: 700; }
    .metric-value { color: #14283f; font-size: 26px; font-weight: 800; margin-top: 5px; }
    .preview-card {
        background: white; border: 1px solid #e2e8f0; border-radius: 14px;
        padding: 20px; color: #263648; line-height: 1.65; white-space: pre-wrap;
    }
    .preview-top { display:flex; align-items:center; gap:10px; margin-bottom:14px; }
    .avatar {
        width: 42px; height: 42px; border-radius: 50%; background: #e8f2fc;
        color: #0a66c2; display:flex; align-items:center; justify-content:center;
        font-weight: 800; font-size: 17px;
    }
    .pill {
        display:inline-block; padding:5px 10px; border-radius:30px;
        background:#eaf3fc; color:#0a66c2; font-size:11px; font-weight:800;
    }
    div.stButton > button {
        border-radius: 10px; font-weight: 700; min-height: 42px;
        border: 1px solid #d8e3ef;
    }
    div.stButton > button[kind="primary"] {
        background: #0a66c2; border-color: #0a66c2;
    }
    .small-note { color:#7b8797; font-size:11px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------- Session state -------------------------
DEFAULTS = {
    "page": "Dashboard",
    "current_post": "",
    "saved_posts": [],
    "generation_count": 0,
    "demo_connected": False,
    "last_topic": "",
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

TONES = [
    "Professional", "Friendly", "Educational", "Inspirational",
    "Storytelling", "Thought Leadership", "Marketing", "Personal Branding",
]
LANGUAGES = ["English", "Urdu", "Roman Urdu"]
LENGTHS = ["Short (80–120 words)", "Medium (150–220 words)", "Long (250–350 words)"]

# ------------------------- Local content engine -------------------------
def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip())


def make_hashtags(topic: str, industry: str, count: int = 5):
    raw = f"{topic} {industry}".lower()
    words = re.findall(r"[a-zA-Z0-9]+", raw)
    stop = {"about", "with", "from", "into", "your", "this", "that", "and", "the", "for"}
    tags = []
    for word in words:
        if len(word) > 2 and word not in stop:
            tag = "#" + word.capitalize()
            if tag not in tags:
                tags.append(tag)
    general = ["#LinkedIn", "#ProfessionalGrowth", "#Learning", "#CareerDevelopment", "#Business"]
    for tag in general:
        if tag not in tags:
            tags.append(tag)
    return " ".join(tags[: max(1, min(count, 12))])


def language_label(language):
    return {
        "English": "Write in clear, natural English.",
        "Urdu": "Write in natural Urdu using Urdu script.",
        "Roman Urdu": "Write in natural Roman Urdu, using familiar Pakistani wording.",
    }.get(language, "Write in clear English.")


def generate_post(topic, industry, audience, tone, length, language, objective, cta, hashtag_count):
    topic = clean_text(topic)
    industry = clean_text(industry) or "professional development"
    audience = clean_text(audience) or "professionals and business owners"
    objective = clean_text(objective) or "share a useful perspective"
    cta = clean_text(cta) or "What has your experience been? Share your thoughts in the comments."

    if language == "Urdu":
        opening = f"آج میں ایک اہم موضوع پر بات کرنا چاہتا ہوں: {topic}۔"
        body = (
            f"{industry} میں کامیابی صرف معلومات رکھنے سے نہیں آتی، بلکہ ان پر مستقل عمل کرنے سے آتی ہے۔\n\n"
            f"{audience} کے لیے چند باتیں اہم ہیں:\n"
            f"• مقصد واضح رکھیں۔\n• چھوٹے مگر مستقل اقدامات کریں۔\n• نتائج کا جائزہ لیتے رہیں۔\n\n"
            f"میرا مقصد یہ ہے کہ {objective}۔ یاد رکھیں، بہتری ایک مسلسل عمل ہے۔"
        )
        ending = cta if any("\u0600" <= ch <= "\u06FF" for ch in cta) else "آپ کی اس بارے میں کیا رائے ہے؟ کمنٹس میں ضرور بتائیں۔"
    elif language == "Roman Urdu":
        opening = f"Aaj main aik important topic par baat karna chahta hoon: {topic}."
        body = (
            f"{industry} mein kamyabi sirf maloomat hasil karne se nahi aati, balkay un par lagataar amal karne se aati hai.\n\n"
            f"{audience} ke liye kuch baatein yaad rakhna zaroori hain:\n"
            f"• Apna maqsad clear rakhein.\n• Chhotay lekin consistent steps lein.\n• Apni progress ko regularly review karein.\n\n"
            f"Mera maqsad hai ke {objective}. Behtari aik continuous process hai."
        )
        ending = cta if re.search(r"[a-zA-Z]", cta) else "Aapka is bare mein kya experience hai? Comments mein zaroor batayein."
    else:
        tone_openers = {
            "Professional": f"One important topic deserves more attention: {topic}.",
            "Friendly": f"Let's talk about something that can make a real difference: {topic}.",
            "Educational": f"Here is a practical perspective on {topic}.",
            "Inspirational": f"Progress often begins with one decision: taking {topic} seriously.",
            "Storytelling": f"I've been thinking about a lesson that {topic} teaches us.",
            "Thought Leadership": f"The conversation around {topic} needs a more practical perspective.",
            "Marketing": f"Want to create better outcomes through {topic}? Start with the fundamentals.",
            "Personal Branding": f"One topic I keep coming back to in my professional journey is {topic}.",
        }
        opening = tone_openers.get(tone, f"Let's explore {topic}.")
        body = (
            f"In {industry}, progress rarely comes from one big move. It comes from clear priorities, "
            f"consistent execution, and a willingness to learn.\n\n"
            f"For {audience}, three practical principles matter:\n"
            f"• Start with a clearly defined goal.\n"
            f"• Focus on useful actions instead of unnecessary complexity.\n"
            f"• Review what is working, learn from what is not, and improve continuously.\n\n"
            f"This post is intended to {objective}. The key takeaway is simple: make the next step practical, "
            f"measure progress, and keep improving."
        )
        ending = cta

    if length.startswith("Short"):
        body = body.split("\n\n")[0] + "\n\n" + (
            "Keep the process simple, stay consistent, and focus on meaningful progress."
            if language == "English" else
            "سادہ طریقہ اپنائیں، مستقل مزاج رہیں اور بہتر نتائج پر توجہ دیں۔"
            if language == "Urdu" else
            "Process ko simple rakhein, consistency maintain karein aur meaningful progress par focus karein."
        )
    elif length.startswith("Long"):
        extra = (
            "\n\nA practical way to begin is to choose one small action, give it a clear deadline, "
            "and review the outcome. Small improvements become valuable when they are repeated."
            if language == "English" else
            "\n\nعملی آغاز کے لیے ایک چھوٹا قدم منتخب کریں، اس کے لیے وقت مقرر کریں اور نتیجے کا جائزہ لیں۔"
            if language == "Urdu" else
            "\n\nShuruat ke liye aik chhota action choose karein, uski deadline set karein aur result review karein."
        )
        body += extra

    hashtags = make_hashtags(topic, industry, hashtag_count)
    return f"{opening}\n\n{body}\n\n{ending}\n\n{hashtags}"


def generate_hooks(topic, tone, language, count=5):
    topic = clean_text(topic) or "professional growth"
    if language == "Urdu":
        hooks = [
            f"{topic} کے بارے میں ایک ایسی بات جو اکثر نظر انداز ہو جاتی ہے۔",
            f"اگر آپ {topic} میں بہتری چاہتے ہیں تو یہ بات یاد رکھیں۔",
            f"{topic} میں کامیابی کا آغاز ایک درست فیصلے سے ہوتا ہے۔",
            f"کیا آپ نے کبھی سوچا کہ {topic} میں اصل فرق کہاں پیدا ہوتا ہے؟",
            f"آج {topic} کے بارے میں ایک عملی سبق شیئر کرنا چاہتا ہوں۔",
        ]
    elif language == "Roman Urdu":
        hooks = [
            f"{topic} ke bare mein aik aisi baat jo aksar ignore ho jati hai.",
            f"Agar aap {topic} mein behtari chahte hain to ye baat yaad rakhein.",
            f"{topic} mein kamyabi ka aghaz aik sahi decision se hota hai.",
            f"Kya aap ne kabhi socha {topic} mein asal farq kahan aata hai?",
            f"Aaj {topic} ke hawalay se aik practical lesson share karta hoon.",
        ]
    else:
        hooks = [
            f"One thing about {topic} that professionals often overlook.",
            f"If you want to improve at {topic}, start with this.",
            f"The biggest shift in {topic} begins with a better question.",
            f"What if we approached {topic} more practically?",
            f"Here is a lesson about {topic} worth sharing.",
        ]
    return hooks[:count]


def generate_ideas(niche, audience, objective, language):
    niche = clean_text(niche) or "professional development"
    audience = clean_text(audience) or "LinkedIn professionals"
    ideas_en = [
        f"5 practical lessons about {niche} for {audience}",
        f"Common mistakes people make when starting in {niche}",
        f"What I wish I knew earlier about {niche}",
        f"A simple step-by-step guide to improving in {niche}",
        f"Myths vs. facts: what people misunderstand about {niche}",
        f"How to measure progress in {niche}",
        f"A useful tool or habit that makes {niche} easier",
        f"Three questions to ask before making a decision about {niche}",
        f"A short case-study format: challenge, action, lesson in {niche}",
        f"One trend worth watching in {niche} (verify facts before posting)",
    ]
    if language == "Roman Urdu":
        return [f"{niche} ke hawalay se {audience} ke liye: {x}" for x in ideas_en]
    if language == "Urdu":
        return [f"{niche} کے حوالے سے {audience} کے لیے: {x}" for x in [
            "پانچ عملی اسباق", "عام غلطیاں اور ان کا حل", "وہ باتیں جو پہلے معلوم ہونی چاہئیں",
            "آسان مرحلہ وار رہنمائی", "غلط فہمیاں اور حقائق", "ترقی ناپنے کے طریقے",
            "ایک مفید ٹول یا عادت", "فیصلے سے پہلے پوچھنے والے سوالات",
            "مسئلہ، عمل اور سیکھنے کا سبق", "ایک اہم رجحان جس کی تصدیق ضروری ہے"
        ]]
    return ideas_en


def rewrite_post(text, tone, language):
    text = clean_text(text)
    if not text:
        return ""
    # A transparent local rewrite: clean spacing and add a simple structure.
    sentences = re.split(r"(?<=[.!?۔])\s+", text)
    cleaned = "\n\n".join(s.strip() for s in sentences if s.strip())
    if language == "Roman Urdu":
        intro = "Aik behtar aur zyada clear version:\n\n"
    elif language == "Urdu":
        intro = "ایک بہتر اور واضح انداز:\n\n"
    else:
        intro = "A clearer, more structured version:\n\n"
    return intro + cleaned + "\n\nWhat would you add to this perspective?"


def improve_grammar(text):
    text = (text or "").strip()
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


# ------------------------- Reusable UI -------------------------
def hero(title, subtitle):
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def section_heading(title, subtitle=""):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="muted">{subtitle}</div>', unsafe_allow_html=True)


def show_preview(post, editable_key="post_editor"):
    if not post:
        st.info("Your generated content will appear here.")
        return
    edited = st.text_area(
        "Edit your LinkedIn post",
        value=post,
        height=300,
        key=editable_key,
        help="You can edit this content before saving or publishing.",
    )
    st.caption(f"Character count: {len(edited):,}")
    st.markdown("**LinkedIn-style preview**")
    st.markdown(
        f"""
        <div class="preview-card">
            <div class="preview-top">
                <div class="avatar">You</div>
                <div><b>Your Name</b><br><span class="small-note">LinkedIn member · Preview only</span></div>
            </div>
            {edited.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(chr(10), "<br>")}
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Copy your post using the copy control on the text block below.")
    st.code(edited, language=None)
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("💾 Save Post", use_container_width=True, key=f"save_{editable_key}"):
            record = {
                "id": hashlib.sha1((edited + str(datetime.now())).encode()).hexdigest()[:10],
                "text": edited,
                "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "status": "Draft",
            }
            st.session_state.saved_posts.insert(0, record)
            st.success("Post saved in this session.")
    with c2:
        if st.button("↻ Use as Current Post", use_container_width=True, key=f"use_{editable_key}"):
            st.session_state.current_post = edited
            st.success("Post is ready in the editor.")
    with c3:
        if st.button("🧹 Clear Editor", use_container_width=True, key=f"clear_{editable_key}"):
            st.session_state.current_post = ""
            st.rerun()


# ------------------------- Sidebar -------------------------
with st.sidebar:
    st.markdown("## 💼 LinkedIn Post Agent")
    st.caption("Your Smart LinkedIn Content Assistant")
    st.markdown("---")
    pages = [
        "Dashboard", "AI Post Writer", "Content Ideas", "Hook Generator",
        "Hashtag Generator", "Post Rewriter", "Saved Posts", "Settings",
    ]
    selected = st.radio("WORKSPACE", pages, index=pages.index(st.session_state.page))
    st.session_state.page = selected
    st.markdown("---")
    if st.session_state.demo_connected:
        st.success("Demo profile connected")
    else:
        st.info("LinkedIn not connected")
    st.caption("Local demo engine · No external AI API")

# ------------------------- Main pages -------------------------
page = st.session_state.page

if page == "Dashboard":
    hero("Create content that moves your career forward.", "Your workspace for planning, writing, and polishing LinkedIn content.")
    st.markdown('<span class="pill">LOCAL DEMO MODE</span>', unsafe_allow_html=True)
    st.write("")
    a, b, c = st.columns(3)
    with a:
        st.markdown(f'<div class="metric-card"><div class="metric-label">POSTS GENERATED</div><div class="metric-value">{st.session_state.generation_count}</div></div>', unsafe_allow_html=True)
    with b:
        st.markdown(f'<div class="metric-card"><div class="metric-label">SAVED POSTS</div><div class="metric-value">{len(st.session_state.saved_posts)}</div></div>', unsafe_allow_html=True)
    with c:
        st.markdown(f'<div class="metric-card"><div class="metric-label">LINKEDIN STATUS</div><div class="metric-value" style="font-size:19px">{"Demo only" if st.session_state.demo_connected else "Not connected"}</div></div>', unsafe_allow_html=True)
    st.write("")
    section_heading("Welcome to your content studio", "Choose a tool to get started.")
    cols = st.columns(2)
    quick = [
        ("✍️ AI Post Writer", "Turn a topic into a structured LinkedIn post."),
        ("💡 Content Ideas", "Find useful topics for your audience."),
        ("🎯 Hook Generator", "Create stronger opening lines."),
        ("#️⃣ Hashtag Generator", "Build a focused set of hashtags."),
    ]
    for i, (title, desc) in enumerate(quick):
        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(f"### {title}")
                st.caption(desc)
                target = title.split(" ", 1)[1]
                if st.button("Open tool →", key=f"quick_{i}", use_container_width=True):
                    st.session_state.page = target
                    st.rerun()
    st.write("")
    with st.container(border=True):
        section_heading("LinkedIn connection", "This first version uses demo mode. No real account is connected.")
        st.warning("Real LinkedIn sign-in and publishing will be added in a later version after registering a LinkedIn Developer application.")
        if not st.session_state.demo_connected:
            if st.button("Enable Demo Profile", type="primary"):
                st.session_state.demo_connected = True
                st.rerun()
        else:
            if st.button("Disconnect Demo Profile"):
                st.session_state.demo_connected = False
                st.rerun()

elif page == "AI Post Writer":
    hero("AI Post Writer", "Create a structured LinkedIn post from your idea.")
    left, right = st.columns([1, 1], gap="large")
    with left:
        with st.container(border=True):
            section_heading("Post brief", "Give the writing engine a little context.")
            topic = st.text_input("Topic or keyword", placeholder="e.g. Personal branding, digital marketing, SEO")
            industry = st.text_input("Industry or niche", placeholder="e.g. Digital marketing")
            audience = st.text_input("Target audience", placeholder="e.g. Small business owners")
            tone = st.selectbox("Writing tone", TONES)
            length = st.selectbox("Post length", LENGTHS, index=1)
            language = st.selectbox("Language", LANGUAGES)
            objective = st.text_input("Content objective", placeholder="e.g. Share practical lessons")
            cta = st.text_input("Call to action", placeholder="e.g. What do you think?")
            hashtag_count = st.slider("Number of hashtags", 1, 12, 5)
            if st.button("✨ Generate LinkedIn Post", type="primary", use_container_width=True):
                if not clean_text(topic):
                    st.error("Please enter a topic first.")
                else:
                    st.session_state.current_post = generate_post(
                        topic, industry, audience, tone, length, language, objective, cta, hashtag_count
                    )
                    st.session_state.last_topic = topic
                    st.session_state.generation_count += 1
                    st.rerun()
    with right:
        section_heading("Your post", "Review and edit the content before using it.")
        show_preview(st.session_state.current_post, "writer_editor")

elif page == "Content Ideas":
    hero("Content Ideas", "Plan useful topics for your LinkedIn audience.")
    with st.container(border=True):
        niche = st.text_input("Your industry or niche", placeholder="e.g. SEO, entrepreneurship, recruitment")
        audience = st.text_input("Who do you want to reach?", placeholder="e.g. Founders and marketers")
        objective = st.selectbox("Main objective", ["Educate my audience", "Build personal brand", "Generate conversations", "Promote a service", "Share experience"])
        language = st.selectbox("Language", LANGUAGES, key="ideas_lang")
        if st.button("Generate Content Ideas", type="primary"):
            if not clean_text(niche):
                st.error("Please enter your niche.")
            else:
                st.session_state.idea_results = generate_ideas(niche, audience, objective, language)
    if "idea_results" in st.session_state:
        section_heading("Your content ideas")
        for i, idea in enumerate(st.session_state.idea_results, 1):
            st.markdown(f"**{i}. {idea}**")
            if st.button("Use this topic", key=f"use_idea_{i}"):
                st.session_state.last_topic = idea
                st.session_state.page = "AI Post Writer"
                st.rerun()

elif page == "Hook Generator":
    hero("Hook Generator", "Create opening lines that encourage people to keep reading.")
    with st.container(border=True):
        topic = st.text_input("What is your post about?", placeholder="e.g. Building a business")
        tone = st.selectbox("Tone", TONES, key="hook_tone")
        language = st.selectbox("Language", LANGUAGES, key="hook_language")
        count = st.slider("Number of hooks", 3, 5, 5)
        if st.button("Generate Hooks", type="primary"):
            if not clean_text(topic):
                st.error("Please enter a topic.")
            else:
                st.session_state.hook_results = generate_hooks(topic, tone, language, count)
    if "hook_results" in st.session_state:
        section_heading("Generated hooks")
        for i, hook in enumerate(st.session_state.hook_results, 1):
            with st.container(border=True):
                st.write(f"**{i}. {hook}**")
                st.code(hook, language=None)

elif page == "Hashtag Generator":
    hero("Hashtag Generator", "Create a relevant hashtag set for your topic.")
    with st.container(border=True):
        topic = st.text_input("Topic or keyword", placeholder="e.g. Leadership")
        industry = st.text_input("Industry", placeholder="e.g. Business")
        count = st.slider("Number of hashtags", 1, 12, 5)
        if st.button("Generate Hashtags", type="primary"):
            if not clean_text(topic):
                st.error("Please enter a topic.")
            else:
                st.session_state.hashtag_results = make_hashtags(topic, industry, count)
    if "hashtag_results" in st.session_state:
        section_heading("Your hashtags")
        st.code(st.session_state.hashtag_results, language=None)
        st.caption("Hashtags are generated from entered keywords and general professional tags. Review relevance before posting.")

elif page == "Post Rewriter":
    hero("Post Rewriter", "Restructure existing content for better readability.")
    with st.container(border=True):
        original = st.text_area("Paste your existing post", height=220, placeholder="Paste your LinkedIn post here...")
        tone = st.selectbox("Preferred tone", TONES, key="rewrite_tone")
        language = st.selectbox("Output language", LANGUAGES, key="rewrite_language")
        if st.button("Rewrite Post", type="primary"):
            if not clean_text(original):
                st.error("Please paste a post first.")
            else:
                st.session_state.rewritten_post = rewrite_post(original, tone, language)
    if "rewritten_post" in st.session_state:
        section_heading("Rewritten content")
        show_preview(st.session_state.rewritten_post, "rewrite_editor")

elif page == "Saved Posts":
    hero("Saved Posts", "Your drafts saved during this browser session.")
    st.info("Demo limitation: saved posts are stored in Streamlit session memory. They may disappear when the session restarts or the app is redeployed. Persistent database storage can be added in a later version.")
    if not st.session_state.saved_posts:
        st.info("You have no saved posts yet. Generate a post and choose Save Post.")
    else:
        for record in st.session_state.saved_posts:
            with st.container(border=True):
                st.caption(f"Saved: {record['created']} · Status: {record['status']}")
                st.write(record["text"])
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Load into editor", key=f"load_{record['id']}", use_container_width=True):
                        st.session_state.current_post = record["text"]
                        st.session_state.page = "AI Post Writer"
                        st.rerun()
                with col2:
                    if st.button("Delete", key=f"delete_{record['id']}", use_container_width=True):
                        st.session_state.saved_posts = [x for x in st.session_state.saved_posts if x["id"] != record["id"]]
                        st.rerun()

elif page == "Settings":
    hero("Settings", "Manage the demo experience and understand its current limits.")
    with st.container(border=True):
        section_heading("Application mode")
        st.markdown("**Current mode:** Local template-based demo")
        st.markdown("**External API:** Not connected")
        st.markdown("**LinkedIn account:** Not authenticated")
        st.markdown("**Publishing:** Disabled in this version")
    with st.container(border=True):
        section_heading("LinkedIn integration")
        st.write("Real LinkedIn OAuth requires a LinkedIn Developer application, approved products/permissions, client ID, client secret, and an exact redirect URL.")
        st.button("Publish to LinkedIn", disabled=True, help="Live publishing is not available in demo mode.")
        st.caption("This disabled control is intentional. The demo must never claim to publish a real LinkedIn post.")
    with st.container(border=True):
        section_heading("About")
        st.write("LinkedIn Post Agent is currently a no-API prototype. Its local content engine uses predefined writing structures, not a live AI model.")
        st.write("A future version can replace the local generation functions with Groq API calls and add secure LinkedIn OAuth and publishing.")

# ------------------------- Footer -------------------------
st.markdown("---")
st.markdown(
    '<div style="text-align:center;color:#8995a5;font-size:11px;">LinkedIn Post Agent · Local Demo Version · Not affiliated with LinkedIn</div>',
    unsafe_allow_html=True,
)
