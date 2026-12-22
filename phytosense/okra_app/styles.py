"""PhytoSense look for the website: the same colours, gradient, pill buttons and bottom bar as the phone app.

make_css(dark) returns the page styles for light or dark mode.
"""

LIGHT = dict(
    bg="#F2FAF1", card="#FFFFFF", border="#D3EBD1", text="#1F3A24", muted="#6B8A72",
    primary="#3E5B3C", on_primary="#FFFFFF", soft="#E2F4E0", nav="#FFFFFF", input="#FFFFFF",
    grad="linear-gradient(180deg, #DDF8D9 0%, #BFE6BA 55%, #79AE73 100%)",
    hero="linear-gradient(135deg, #4E9A5B 0%, #3E5B3C 100%)",
    under=("#DBEAFE", "#1E4F91"), mature=("#FFF3C4", "#7A5A00"), over=("#FDE0E0", "#9B2C2C"),
)
DARK = dict(
    bg="#0E1A11", card="#182A1C", border="#2B4531", text="#E4F2E6", muted="#9DB9A3",
    primary="#8BD18C", on_primary="#0E1A11", soft="#213826", nav="#15251A", input="#1F3524",
    grad="linear-gradient(180deg, #1F3A24 0%, #14261A 55%, #0B140E 100%)",
    hero="linear-gradient(135deg, #2E6B3A 0%, #1F3A24 100%)",
    under=("#1C3352", "#9CC6F5"), mature=("#4A3B0A", "#FFD866"), over=("#4A1C1C", "#F5A3A3"),
)

FOREST = "#3E5B3C"
MINT = "#A3D0A1"


def palette(dark):
    return DARK if dark else LIGHT


def make_css(dark=False, auth=False):
    """auth=True gives the welcome / sign-up / log-in pages their full green gradient."""
    p = palette(dark)
    page_bg = p["grad"] if auth else p["bg"]
    return f"""
<style>
:root {{ --text: {p['text']}; --muted: {p['muted']}; --card: {p['card']}; --border: {p['border']};
        --primary: {p['primary']}; --soft: {p['soft']}; }}

/* page */
.stApp {{ background: {page_bg}; background-attachment: fixed; color: {p['text']}; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {{ display: none; }}
.block-container {{ max-width: 980px; padding-top: 2.2rem; padding-bottom: 8rem; }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp li, .stApp label,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stCaptionContainer"] {{ color: {p['text']}; }}
.stApp [data-testid="stCaptionContainer"], .muted {{ color: {p['muted']} !important; }}
.muted {{ font-size: .86rem; }}

/* inputs */
.stApp [data-baseweb="input"], .stApp [data-baseweb="input"] > div, .stApp [data-baseweb="base-input"],
.stApp [data-baseweb="select"] > div, .stApp textarea {{
    background: {p['input']} !important; border-radius: 16px !important; border-color: {p['border']} !important; }}
.stApp input, .stApp textarea {{ color: {p['text']} !important; -webkit-text-fill-color: {p['text']} !important; }}
.stApp [data-testid="stFileUploaderDropzone"] {{ background: {p['soft']}; border: 1.5px dashed {p['border']};
    border-radius: 20px; }}
.stApp [data-testid="stFileUploaderDropzone"] * {{ color: {p['text']}; }}

/* buttons: pills */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, [data-testid="stPopover"] button {{
    border-radius: 999px; min-height: 46px; font-weight: 700; border: 1.5px solid {p['border']};
    background: {p['card']}; color: {p['text']}; }}
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stPopover"] button:hover {{
    border-color: {p['primary']}; color: {p['primary']}; }}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"], .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {{
    background: {p['primary']}; border-color: {p['primary']}; color: {p['on_primary']}; }}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {{
    filter: brightness(1.08); color: {p['on_primary']}; }}
.stButton > button p, .stFormSubmitButton > button p {{ color: inherit !important; font-weight: 700; }}

/* welcome page pills, like the mockup */
.st-key-get_started button {{ background: {MINT} !important; border-color: {MINT} !important; color: {FOREST} !important;
    min-height: 54px; font-size: 1.05rem; box-shadow: 0 6px 16px rgba(30, 60, 30, .18); }}
.st-key-welcome_login button {{ background: {FOREST} !important; border-color: {FOREST} !important; color: #fff !important;
    min-height: 54px; font-size: 1.05rem; box-shadow: 0 6px 16px rgba(30, 60, 30, .25); }}

/* cards */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]),
.stApp [data-testid="stForm"] {{
    background: {p['card']}; border: 1px solid {p['border']} !important; border-radius: 24px !important;
    box-shadow: 0 4px 14px rgba(40, 80, 40, {'.25' if dark else '.06'}); }}
.stApp [data-testid="stForm"] {{ padding: 1.4rem 1.4rem .8rem; }}
div[data-testid="stMetric"] {{ background: {p['card']}; border: 1px solid {p['border']}; border-radius: 20px;
    padding: 14px 18px; }}
div[data-testid="stMetric"] * {{ color: {p['text']}; }}
div[data-testid="stMetricLabel"] * {{ color: {p['muted']} !important; }}
.stApp [data-testid="stExpander"] details {{ background: {p['card']}; border-color: {p['border']}; border-radius: 18px; }}
.stApp [data-testid="stExpander"] summary * {{ color: {p['text']}; }}
.stApp [data-testid="stPopoverBody"] {{ background: {p['card']}; }}

/* brand pieces */
.logo-wrap {{ text-align: center; margin: .2rem 0 .4rem; }}
.logo-wrap img {{ filter: drop-shadow(0 8px 18px rgba(20, 60, 20, .22)); }}
.brand {{ text-align: center; font-size: 2.6rem; font-weight: 800; letter-spacing: .5px;
    color: {'#E4F2E6' if dark else FOREST}; margin: 0; }}
.tagline {{ text-align: center; color: {'#B9D6BE' if dark else '#2F4A2E'}; font-size: 1.05rem; margin: .2rem 0 2rem; }}
.auth-title {{ text-align: center; font-size: 1.7rem; font-weight: 800; color: {p['text']}; margin: .2rem 0 0; }}
.auth-sub {{ text-align: center; color: {p['muted']}; margin: .1rem 0 1rem; }}

.hero {{ background: {p['hero']}; border-radius: 28px; padding: 1.6rem 1.6rem 1.3rem; color: #fff;
    box-shadow: 0 10px 26px rgba(30, 70, 30, .22); margin-bottom: .8rem; }}
.hero h3 {{ color: #fff !important; margin: 0 0 .3rem; font-size: 1.45rem; }}
.hero p {{ color: #E6F5E4 !important; margin: 0; }}
.greet {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 1rem; }}
.greet h2 {{ margin: 0; font-size: 1.7rem; }}
.greet img {{ border-radius: 50%; background: {p['soft']}; padding: 4px; }}
.section {{ font-size: 1.15rem; font-weight: 800; color: {p['text']}; margin: 1.3rem 0 .5rem; }}
.page-title {{ font-size: 2rem; font-weight: 800; color: {p['text']}; margin: 0 0 .2rem; }}

.tile {{ display: flex; gap: 12px; align-items: center; background: {p['card']}; border: 1px solid {p['border']};
    border-radius: 20px; padding: 10px; margin-bottom: 10px; }}
.tile img {{ width: 64px; height: 64px; object-fit: cover; border-radius: 14px; }}
.tile .t-name {{ font-weight: 700; color: {p['text']}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.guide-row {{ display: flex; gap: 10px; align-items: flex-start; margin: .35rem 0; color: {p['text']}; }}
.guide-row .chip {{ min-width: 104px; text-align: center; }}

.chip {{ display: inline-block; padding: 3px 11px; border-radius: 999px; font-size: .8rem; font-weight: 700; margin: 0 4px 4px 0; }}
.chip-under {{ background: {p['under'][0]}; color: {p['under'][1]}; }}
.chip-mature {{ background: {p['mature'][0]}; color: {p['mature'][1]}; }}
.chip-over {{ background: {p['over'][0]}; color: {p['over'][1]}; }}

.podtable {{ width: 100%; border-collapse: collapse; font-size: .9rem; margin-top: .4rem; }}
.podtable th {{ text-align: left; color: {p['muted']}; font-weight: 700; border-bottom: 1px solid {p['border']}; padding: 4px 6px; }}
.podtable td {{ color: {p['text']}; border-bottom: 1px solid {p['border']}; padding: 4px 6px; }}

.profile {{ display: flex; align-items: center; gap: 14px; }}
.avatar {{ width: 62px; height: 62px; border-radius: 50%; background: {p['soft']}; color: {p['primary']};
    display: flex; align-items: center; justify-content: center; font-size: 1.4rem; font-weight: 800; }}

/* the source picker on the Check page */
.st-key-sources button {{ min-height: 74px; border-radius: 20px; }}

/* logout */
.st-key-logout_btn button {{ border-color: #E57373 !important; color: #D9534F !important; background: transparent !important; }}

/* ---------- bottom navigation bar ---------- */
.st-key-bottomnav {{ position: fixed; left: 50%; bottom: 14px; transform: translateX(-50%); z-index: 1000;
    width: min(560px, 94vw); background: {p['nav']}; border: 1px solid {p['border']}; border-radius: 30px;
    padding: 8px 12px 6px; box-shadow: 0 10px 30px rgba(20, 50, 20, {'.5' if dark else '.16'}); }}
.st-key-bottomnav [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 4px !important; align-items: center; }}
.st-key-bottomnav [data-testid="stColumn"], .st-key-bottomnav [data-testid="column"] {{
    min-width: 0 !important; width: auto !important; flex: 1 1 0 !important; }}
.st-key-bottomnav button {{ border: none !important; background: transparent !important; box-shadow: none !important;
    min-height: 52px; width: 100%; padding: 2px 4px; color: {p['muted']} !important; border-radius: 18px; }}
.st-key-bottomnav button > div {{ display: flex; flex-direction: column; align-items: center; gap: 0; }}
.st-key-bottomnav button p {{ font-size: .74rem !important; font-weight: 700; color: inherit !important; margin: 0; }}
.st-key-bottomnav button[kind="primary"], .st-key-bottomnav button[data-testid="stBaseButton-primary"] {{
    background: {p['soft']} !important; color: {p['primary']} !important; }}
.st-key-bottomnav .st-key-nav_check button {{ width: 68px !important; height: 68px; min-height: 68px; border-radius: 50% !important;
    margin: -34px auto 0; display: flex; background: linear-gradient(135deg, #6DBB76 0%, {FOREST} 100%) !important;
    color: #fff !important; border: 4px solid {p['nav']} !important; box-shadow: 0 8px 18px rgba(30, 80, 30, .35) !important; }}
.st-key-bottomnav .st-key-nav_check button p {{ color: #fff !important; }}
.st-key-bottomnav .st-key-nav_check button span {{ color: #fff !important; }}
</style>
"""
