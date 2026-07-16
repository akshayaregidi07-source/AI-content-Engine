"""
app.py - AI Content Engine
One brief in -> five creative assets out.
"""
import streamlit as st
st.set_page_config(page_title="AI Content Engine", page_icon="🎬", layout="wide")
from text_gen import generate_tagline, generate_blog_intro, generate_social_posts
from image_gen import generate_image
from video_gen import generate_video
from config import validate_config

st.title("🎬 AI Content Engine")
st.markdown("One **product brief** → **five campaign assets**.")
st.divider()

st.sidebar.header("📋 Product Brief")
product_name = st.sidebar.text_input("Product name", placeholder="e.g. EcoSnap")
target_audience = st.sidebar.text_input("Target audience", placeholder="e.g. Eco-conscious")
brand_tone = st.sidebar.selectbox("Brand tone", ["professional","playful","premium","eco"], index=0)
generate_btn = st.sidebar.button("🚀 Generate", type="primary", use_container_width=True)

st.sidebar.divider()
st.sidebar.caption("**Techniques:**\nFew-shot\nRole-based\nStructured output\nPrompt formula\nMotion prompt")
for w in validate_config():
    st.sidebar.warning(w)

col_left, col_right = st.columns([1, 1], gap="large")

if generate_btn:
    if not product_name.strip() or not target_audience.strip():
        st.error("Fill in both fields."); st.stop()
    pb = st.progress(0, text="Starting...")
    sts = st.empty()
    with st.spinner("Tagline..."):
        tagline = generate_tagline(product_name, target_audience, brand_tone)
    pb.progress(20, text="Tagline done")
    with st.spinner("Blog..."):
        blog_intro = generate_blog_intro(product_name, target_audience, brand_tone, tagline)
    pb.progress(40, text="Blog done")
    with st.spinner("Social..."):
        social_posts = generate_social_posts(product_name, target_audience, brand_tone)
    pb.progress(60, text="Social done")
    with st.spinner("Image..."):
        image_url = generate_image(product_name, tagline, brand_tone)
    pb.progress(80, text="Image done")
    with st.spinner("Video..."):
        video_url = generate_video(image_url, product_name, brand_tone)
    pb.progress(100, text="Done!")
    sts.success("🎉 Complete!"); pb.empty()
    for k,v in [("tagline",tagline),("blog_intro",blog_intro),("social_posts",social_posts),
                ("image_url",image_url),("video_url",video_url),("product_name",product_name),
                ("brand_tone",brand_tone),("target_audience",target_audience)]:
        st.session_state[k] = v

col_left.markdown("## 📝 Text Assets")
if "tagline" in st.session_state:
    with col_left.container(border=True):
        col_left.markdown("### 🏷 Campaign Tagline\n**Technique:** Few-shot")
        col_left.success(f'"{st.session_state["tagline"]}"')
if "blog_intro" in st.session_state:
    with col_left.container(border=True):
        col_left.markdown("### 📄 Blog Intro\n**Technique:** Role-based")
        col_left.markdown(st.session_state["blog_intro"])
if "social_posts" in st.session_state:
    with col_left.container(border=True):
        col_left.markdown("### 📱 Social Posts\n**Technique:** Structured")
        p = st.session_state["social_posts"]
        tw, ig, li = p.get("twitter",""), p.get("instagram",""), p.get("linkedin","")
        col_left.markdown(f"**🐦 Twitter** ({len(tw)}/280)"); col_left.info(tw)
        col_left.markdown(f"**📸 Instagram** ({len(ig)}/2200)"); col_left.success(ig)
        col_left.markdown(f"**💼 LinkedIn** ({len(li)}/700)"); col_left.warning(li)

col_right.markdown("## 🎨 Visual Assets")
if "image_url" in st.session_state:
    with col_right.container(border=True):
        col_right.markdown("### 🖼 Hero Image\n**Technique:** Prompt formula")
        col_right.image(st.session_state["image_url"], use_container_width=True)
if "video_url" in st.session_state:
    with col_right.container(border=True):
        col_right.markdown("### 🎬 Promo Video\n**Technique:** wan2.6 motion prompt")
        vu = st.session_state["video_url"]
        if "placehold.co" in vu:
            col_right.warning("Video generation failed — check MEDIA_API_KEY and wan2.6 model availability")
            col_right.image(vu, use_container_width=True)
        else:
            col_right.video(vu)

st.divider()
c1,c2 = st.columns(2)
with c1: st.caption("Built with Streamlit · OpenRouter · FLux 1.0 · wan2.6")
with c2:
    if st.button("🔄 Clear"):
        for k in ["tagline","blog_intro","social_posts","image_url","video_url","product_name","brand_tone","target_audience"]:
            st.session_state.pop(k, None)
        st.rerun()
