"""PhytoSense: Streamlit website.

The same look as the PhytoSense phone app.
Before logging in: Welcome -> Sign up / Log in.
After logging in, the bottom bar has Home, Dashboard, the green Check button in the middle, and Settings.
Run locally with:  streamlit run app.py
"""
import base64
import os
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st

from db import compress_image, get_db, validate_signup
from okra_logic import ADVICE, STAGES, detections_from_result, draw_pods, expand_uploads, summarise
from styles import make_css, palette

APP_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(APP_DIR, "model", "best.pt")
LOGO_PATH = os.path.join(APP_DIR, "assets", "phytosense_logo.png")
IMG_SIZE = 512                              # the image size the model was trained on
LOCAL_TZ = ZoneInfo("Asia/Kuala_Lumpur")    # times are shown in this time zone
STAGE_COLORS = {"Under-mature": "#64b5f6", "Mature": "#ffca28", "Over-mature": "#e57373"}
CHIP = {"Under-mature": "chip-under", "Mature": "chip-mature", "Over-mature": "chip-over"}
AUTH_PAGES = ("welcome", "login", "signup")
APP_PAGES = ("home", "dashboard", "check", "settings")

st.set_page_config(page_title="PhytoSense", page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else "🌿",
                   layout="wide", initial_sidebar_state="collapsed")


# ---------- shared resources ----------
@st.cache_resource
def load_db():
    try:
        secrets = st.secrets
    except Exception:
        secrets = None
    return get_db(secrets)


@st.cache_resource
def load_model():
    from ultralytics import YOLO
    return YOLO(MODEL_PATH)


@st.cache_resource
def logo_b64():
    try:
        with open(LOGO_PATH, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except OSError:
        return ""


db = load_db()
state = st.session_state
state.setdefault("page", "welcome")
state.setdefault("user", None)
state.setdefault("last_results", [])
state.setdefault("show_n", 9)
state.setdefault("dark", False)       # light or dark mode, set in Settings
state.setdefault("conf", 0.25)        # default confidence, set in Settings

if state.user is None and state.page not in AUTH_PAGES:
    state.page = "welcome"
if state.user is not None and state.page not in APP_PAGES:
    state.page = "home"
st.markdown(make_css(state.dark, auth=state.page in AUTH_PAGES), unsafe_allow_html=True)


# ---------- helpers ----------
def set_page(page):
    state.page = page


def logout():
    state.user = None
    state.last_results = []
    state.page = "welcome"


def stretch(fn, *args, **kwargs):
    """Full-width elements: newer Streamlit uses width='stretch', older uses use_container_width=True."""
    try:
        return fn(*args, width="stretch", **kwargs)
    except Exception:
        return fn(*args, use_container_width=True, **kwargs)


def local_time(iso):
    try:
        return datetime.fromisoformat(iso).astimezone(LOCAL_TZ).strftime("%d %b %Y, %I:%M %p")
    except ValueError:
        return iso


def chips(counts):
    return " ".join(f"<span class='chip {CHIP[s]}'>{s}: {counts.get(s, 0)}</span>" for s in STAGES)


def html(text):
    st.markdown(text, unsafe_allow_html=True)


def logo(size):
    b64 = logo_b64()
    if b64:
        html(f"<div class='logo-wrap'><img src='data:image/png;base64,{b64}' width='{size}' alt='PhytoSense'></div>")


def themed(chart):
    """Chart text and grid colours that read well in light and dark mode."""
    p = palette(state.dark)
    return (chart.configure_axis(labelColor=p["muted"], titleColor=p["muted"], gridColor=p["border"],
                                 domainColor=p["border"], tickColor=p["border"])
            .configure_legend(labelColor=p["text"], titleColor=p["text"])
            .configure_view(strokeWidth=0)
            .properties(background="transparent"))


def pod_table(pods):
    rows = "".join(f"<tr><td>{p['pod']}</td><td>{p['stage']}</td><td>{p['confidence']:.0%}</td></tr>" for p in pods)
    html(f"<table class='podtable'><tr><th>Pod</th><th>Stage</th><th>Confidence</th></tr>{rows}</table>")


def first_name():
    return (state.user.get("name") or "there").split()[0]


def checks_today(checks):
    today = datetime.now(LOCAL_TZ).date()
    out = []
    for c in checks:
        try:
            if datetime.fromisoformat(c["created_at"]).astimezone(LOCAL_TZ).date() == today:
                out.append(c)
        except ValueError:
            pass
    return out


# ---------- pages: before logging in ----------
def page_welcome():
    st.write("")
    logo(190)
    html("<p class='brand'>PhytoSense</p><p class='tagline'>Check your okra. Harvest at the right time.</p>")
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid:
        stretch(st.button, "Get Started", key="get_started", on_click=set_page, args=("signup",))
        stretch(st.button, "Log in", key="welcome_login", on_click=set_page, args=("login",))


def auth_header(title, subtitle):
    stretch(st.button, "← Back", key="auth_back", on_click=set_page, args=("welcome",))
    logo(96)
    html(f"<p class='auth-title'>{title}</p><p class='auth-sub'>{subtitle}</p>")


def page_login():
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        auth_header("Welcome back", "Log in to see your okra results")
        with st.form("login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = stretch(st.form_submit_button, "Log in", type="primary")
        if submitted:
            user = db.verify_user(email, password)
            if user:
                state.user, state.page = user, "home"
                st.rerun()
            st.error("Wrong email or password.")
        html("<p class='auth-sub'>Don't have an account?</p>")
        stretch(st.button, "Sign up", key="to_signup", on_click=set_page, args=("signup",))


def page_signup():
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        auth_header("Create your account", "Your results are saved to it")
        with st.form("signup"):
            name = st.text_input("Full name")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password", help="At least 6 characters")
            confirm = st.text_input("Confirm password", type="password")
            submitted = stretch(st.form_submit_button, "Sign up", type="primary")
        if submitted:
            error = validate_signup(name, email, password, confirm)
            if error:
                st.error(error)
            else:
                user, error = db.create_user(name, email, password)
                if error:
                    st.error(error)
                else:
                    state.user, state.page = user, "home"
                    st.rerun()
        html("<p class='auth-sub'>Already have an account?</p>")
        stretch(st.button, "Log in", key="to_login", on_click=set_page, args=("login",))


# ---------- bottom navigation bar ----------
def bottom_nav():
    with st.container(key="bottomnav"):
        cols = st.columns([1, 1, 1.15, 1, 1])
        items = [(0, "home", "Home", ":material/home:"), (1, "dashboard", "Dashboard", ":material/insert_chart:"),
                 (3, "settings", "Settings", ":material/settings:")]
        for i, page, label, icon in items:
            with cols[i]:
                stretch(st.button, label, key=f"nav_{page}", icon=icon, on_click=set_page, args=(page,),
                        type="primary" if state.page == page else "secondary")
        with cols[2]:
            st.button("Check", key="nav_check", icon=":material/add_a_photo:", on_click=set_page, args=("check",),
                      help="Check okra pods: camera, gallery, files / ZIP or folder")
        # the 5th column stays empty so Settings sits to the right of the centre button, like the phone app


# ---------- pages: after logging in ----------
def recent_tile(c):
    img = db.get_image(state.user["id"], c["id"])
    thumb = f"<img src='data:image/jpeg;base64,{base64.b64encode(img).decode()}'>" if img else ""
    html(f"<div class='tile'>{thumb}<div style='min-width:0'>"
         f"<div class='t-name'>{c['filename'] or 'Photo'}</div>"
         f"<div class='muted'>{local_time(c['created_at'])}</div>{chips(c)}</div></div>")


def page_home():
    b64 = logo_b64()
    today = datetime.now(LOCAL_TZ).strftime("%A, %d %B")
    html(f"<div class='greet'><div><h2>Hi, {first_name()} 👋</h2><span class='muted'>{today}</span></div>"
         + (f"<img src='data:image/png;base64,{b64}' width='54'>" if b64 else "") + "</div>")
    html("<div class='hero'><h3>Is your okra ready?</h3>"
         "<p>Take or upload a photo. PhytoSense finds every pod and tells you which ones to harvest.</p></div>")
    st.button("Start a check", key="home_start", type="primary", icon=":material/add_a_photo:",
              on_click=set_page, args=("check",))

    checks = db.list_checks(state.user["id"])
    today_checks = checks_today(checks)
    m1, m2 = st.columns(2)
    m1.metric("Checked today", len(today_checks))
    m2.metric("Ready today", sum(int(x["Mature"]) for x in today_checks))

    head, more = st.columns([3, 1])
    with head:
        html("<div class='section'>Recent checks</div>")
    if checks:
        with more:
            st.write("")
            st.button("See all", key="see_all", on_click=set_page, args=("dashboard",))
        for c in checks[:3]:
            recent_tile(c)
    else:
        with st.container(border=True):
            html("<b>No checks yet</b><br><span class='muted'>Press the green Check button below to start.</span>")

    html("<div class='section'>Maturity guide</div>")
    with st.container(border=True):
        html("".join(f"<div class='guide-row'><span class='chip {CHIP[s]}'>{s}</span><span>{ADVICE[s]}</span></div>"
                     for s in STAGES))


def run_checks(files, conf):
    """Detect pods in every uploaded photo, save each result to the database, and return the results."""
    if not os.path.exists(MODEL_PATH):
        st.error("Model file not found. Copy your trained best.pt into the model folder: model/best.pt")
        return []
    images, skipped = expand_uploads(files)
    if skipped:
        with st.expander(f"{len(skipped)} file(s) skipped"):
            for s in skipped:
                st.write("•", s)
    if not images:
        st.warning("No photos to check. Upload .jpg, .jpeg, .png or .webp photos, or a .zip of a folder.")
        return []

    model = load_model()
    results = []
    bar = st.progress(0.0, text="Checking the pods...")
    for i, (name, img) in enumerate(images, 1):
        r = model.predict(img, imgsz=IMG_SIZE, conf=conf, verbose=False)[0]
        pods = detections_from_result(r, model.names)
        counts, lines = summarise(pods)
        jpeg = compress_image(draw_pods(img, pods))
        db.save_check(state.user["id"], name, counts, pods, jpeg)
        results.append({"name": name, "counts": counts, "lines": lines, "pods": pods, "image": jpeg})
        bar.progress(i / len(images), text=f"Checked {i} of {len(images)}: {name}")
    bar.empty()
    return results


def page_check():
    html("<p class='page-title'>Check pods</p>")
    st.caption("Add photos of your okra plants, then press Check pods. Every result is saved to your dashboard.")

    files = []
    tab_cam, tab_gallery, tab_files, tab_folder = st.tabs(
        ["📷 Camera", "🖼️ Gallery", "📄 Files / ZIP", "📁 Folder"])
    with tab_cam:
        cam = st.camera_input("Point the camera at the pods")
        if cam is not None:
            stamp = datetime.now(LOCAL_TZ).strftime("%Y%m%d_%H%M%S")
            files.append(SimpleNamespace(name=f"camera_{stamp}.jpg", getvalue=cam.getvalue))
    with tab_gallery:
        photos = st.file_uploader("Choose one or more photos", type=["jpg", "jpeg", "png", "webp", "bmp"],
                                  accept_multiple_files=True, key="gallery")
        files += photos or []
    with tab_files:
        uploaded = st.file_uploader("Choose photos or a .zip file", type=["jpg", "jpeg", "png", "webp", "bmp", "zip"],
                                    accept_multiple_files=True, key="files")
        files += uploaded or []
    with tab_folder:
        st.caption("Upload a whole folder of photos. If your browser can't pick a folder, zip it and upload the .zip.")
        try:
            folder = st.file_uploader("Choose a folder", accept_multiple_files="directory", key="folder_dir")
            files += folder or []
        except Exception:
            st.info("Folder picking needs a newer Streamlit version. Upload the folder as a .zip below instead.")
        zipped = st.file_uploader("Or upload a zipped folder (.zip)", type=["zip"], key="folder_zip")
        if zipped is not None:
            files.append(zipped)

    with st.container(border=True):
        n = len(files)
        html(f"<b>{n} item(s) ready to check</b>" if n else "<b>No photos added yet</b>")
        conf = st.slider("Confidence", 0.10, 0.90, float(state.conf), 0.05,
                         help="Lower it if pods are missed; raise it if leaves get boxed.")
    if stretch(st.button, "Check pods", key="run_check", type="primary", icon=":material/search:", disabled=n == 0):
        state.last_results = run_checks(files, conf)

    results = state.last_results
    if results:
        html(f"<div class='section'>Results: {len(results)} photo(s)</div>")
        totals = {s: sum(r["counts"][s] for r in results) for s in STAGES}
        cols = st.columns(4)
        cols[0].metric("Pods found", sum(totals.values()))
        for col, s in zip(cols[1:], STAGES):
            col.metric(s, totals[s])

        for r in results:
            with st.container(border=True):
                left, right = st.columns([1.3, 1])
                with left:
                    stretch(st.image, r["image"])
                with right:
                    html(f"<b>{r['name']}</b><br>{chips(r['counts'])}")
                    for kind, text in r["lines"]:
                        getattr(st, kind)(text)
                    if r["pods"]:
                        pod_table(r["pods"])
        stretch(st.button, "View dashboard", key="to_dashboard", icon=":material/insert_chart:",
                on_click=set_page, args=("dashboard",))


def delete_check(check_id):
    db.delete_check(state.user["id"], check_id)


def page_dashboard():
    html("<p class='page-title'>Dashboard</p>")
    st.caption(f"All your saved results, {first_name()}.")
    checks = db.list_checks(state.user["id"])

    if not checks:
        with st.container(border=True):
            logo(80)
            html("<p class='auth-title'>No results yet</p>"
                 "<p class='auth-sub'>Check your first okra photo and your results will appear here.</p>")
            stretch(st.button, "Start a check", key="dash_start", type="primary", on_click=set_page, args=("check",))
        return

    df = pd.DataFrame(checks)
    df["Date"] = df["created_at"].map(local_time)
    df["day"] = pd.to_datetime(df["created_at"], utc=True).dt.tz_convert(LOCAL_TZ).dt.date

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Photos checked", len(df))
    c2.metric("Pods found", int(df["total"].sum()))
    c3.metric("Ready to harvest", int(df["Mature"].sum()))
    c4.metric("Over-mature", int(df["Over-mature"].sum()))

    st.write("")
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            html("<b>Pods by stage</b>")
            by_stage = pd.DataFrame({"Stage": STAGES, "Pods": [int(df[s].sum()) for s in STAGES]})
            chart = alt.Chart(by_stage).mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8).encode(
                x=alt.X("Stage:N", sort=STAGES, title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("Pods:Q", title="Pods"),
                color=alt.Color("Stage:N", scale=alt.Scale(domain=STAGES, range=[STAGE_COLORS[s] for s in STAGES]),
                                legend=None),
                tooltip=["Stage", "Pods"]).properties(height=260)
            stretch(st.altair_chart, themed(chart))
    with right:
        with st.container(border=True):
            html("<b>Pods found per day</b>")
            daily = df.groupby("day")[STAGES].sum().reset_index().melt("day", var_name="Stage", value_name="Pods")
            chart = alt.Chart(daily).mark_bar().encode(
                x=alt.X("day:T", title=None),
                y=alt.Y("Pods:Q", stack=True, title="Pods"),
                color=alt.Color("Stage:N", scale=alt.Scale(domain=STAGES, range=[STAGE_COLORS[s] for s in STAGES]),
                                legend=alt.Legend(orient="bottom", title=None)),
                order=alt.Order("Stage:N"),
                tooltip=[alt.Tooltip("day:T", title="Day"), "Stage", "Pods"]).properties(height=260)
            stretch(st.altair_chart, themed(chart))

    html("<div class='section'>Saved results</div>")
    show = st.radio("Show", ["All", "Ready to harvest", "Over-mature", "No pods found"],
                    horizontal=True, label_visibility="collapsed")
    view = {"All": df, "Ready to harvest": df[df["Mature"] > 0],
            "Over-mature": df[df["Over-mature"] > 0], "No pods found": df[df["total"] == 0]}[show]
    if view.empty:
        st.info("No results match this filter.")

    rows = view.head(state.show_n).to_dict("records")
    for start in range(0, len(rows), 3):
        for col, r in zip(st.columns(3), rows[start:start + 3]):
            with col:
                with st.container(border=True):
                    img = db.get_image(state.user["id"], r["id"])
                    if img:
                        stretch(st.image, img)
                    html(f"<b>{r['filename'] or 'Photo'}</b><br><span class='muted'>{r['Date']}</span><br>{chips(r)}")
                    if r["Mature"]:
                        st.success(f"{r['Mature']} ready to harvest")
                    elif r["Over-mature"]:
                        st.error(f"{r['Over-mature']} past harvest time")
                    elif r["total"]:
                        st.info("Not ready yet")
                    else:
                        st.warning("No pods found")
                    with st.popover("🗑 Delete"):
                        st.write("Delete this result? This can't be undone.")
                        st.button("Yes, delete", key=f"del_{r['id']}", on_click=delete_check, args=(r["id"],))
    if len(view) > state.show_n:
        if st.button(f"Show more ({len(view) - state.show_n} more)"):
            state.show_n += 9
            st.rerun()

    html("<div class='section'>All results</div>")
    table = view[["Date", "filename", "total"] + STAGES].rename(columns={"filename": "Photo", "total": "Pods"})
    stretch(st.dataframe, table, hide_index=True)
    st.download_button("Download results (CSV)", table.to_csv(index=False), "okra_results.csv", "text/csv")


def _set_theme():
    state.dark = state.theme_choice == "Dark"


def _set_conf():
    state.conf = state.conf_choice


def page_settings():
    html("<p class='page-title'>Settings</p>")
    user = state.user
    name = (user.get("name") or "").strip()
    initials = "".join(w[0].upper() for w in name.split()[:2]) or "🌿"
    with st.container(border=True):
        html(f"<div class='profile'><div class='avatar'>{initials}</div><div>"
             f"<div style='font-size:1.15rem;font-weight:800'>{name or 'Okra farmer'}</div>"
             f"<div class='muted'>{user.get('email', '')}</div></div></div>")

    html("<div class='section'>Appearance</div>")
    with st.container(border=True):
        st.radio("Theme", ["Light", "Dark"], index=1 if state.dark else 0, horizontal=True,
                 key="theme_choice", on_change=_set_theme)

    html("<div class='section'>Detection</div>")
    with st.container(border=True):
        st.slider("Default confidence", 0.10, 0.90, float(state.conf), 0.05, key="conf_choice", on_change=_set_conf,
                  help="Pods the model is less sure about than this are hidden. 0.25 suits most photos.")

    html("<div class='section'>About</div>")
    with st.container(border=True):
        b64 = logo_b64()
        html((f"<img src='data:image/png;base64,{b64}' width='44' style='vertical-align:middle'> " if b64 else "")
             + "<b style='font-size:1.1rem'>PhytoSense</b>")
        html("<p class='muted'>Finds okra pods in your photos and labels their maturity with a YOLO model, "
             "so you know which pods to harvest.</p>")
        html("".join(f"<div class='guide-row'><span class='chip {CHIP[s]}'>{s}</span><span>{ADVICE[s]}</span></div>"
                     for s in STAGES))
        st.caption(f"Final year project, Universiti Putra Malaysia. Data stored in: {db.name}")

    st.write("")
    with st.container(key="logout_btn"):
        with stretch(st.popover, "🚪 Log out"):
            st.write("Log out of PhytoSense? Your results stay saved in your account.")
            st.button("Yes, log out", key="logout_yes", type="primary", on_click=logout)


# ---------- router ----------
if state.user is None:
    {"welcome": page_welcome, "login": page_login, "signup": page_signup}[state.page]()
else:
    {"home": page_home, "dashboard": page_dashboard, "check": page_check, "settings": page_settings}[state.page]()
    if state.user is not None:
        bottom_nav()
