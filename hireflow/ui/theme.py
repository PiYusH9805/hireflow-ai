import streamlit as st


def apply_theme():
    st.markdown('''<style>
    :root {--hf-navy:#102B43;--hf-teal:#0F766E;--hf-mist:#F5F8FA;--hf-line:#DCE5ED;}
    .stApp {background:linear-gradient(150deg,#F8FAFC 0%,#F2F7F8 55%,#F7FBFC 100%);}
    .block-container {max-width:1320px;padding-top:2rem;padding-bottom:3rem;}
    h1,h2,h3 {letter-spacing:-0.035em;color:var(--hf-navy);}
    [data-testid="stSidebar"] {border-right:1px solid var(--hf-line);background:#FFFFFF;}
    [data-testid="stMetric"] {background:rgba(255,255,255,.86);border:1px solid var(--hf-line);border-radius:16px;padding:18px;box-shadow:0 8px 24px rgba(15,42,67,.045);}
    [data-testid="stMetricLabel"] {color:#516174;}
    [data-testid="stForm"] {background:#FFF;border:1px solid var(--hf-line);border-radius:16px;padding:6px;}
    .hf-hero {background:linear-gradient(120deg,#102B43,#0E5E67);color:white;border-radius:22px;padding:38px;margin-bottom:26px;box-shadow:0 16px 40px rgba(16,43,67,.16);}
    .hf-kicker {font-size:11px;letter-spacing:2px;font-weight:700;color:#9AE6DA;}
    .hf-hero h1 {color:white;font-size:36px;padding:12px 0;}
    .hf-hero p {color:#D6E6EA;max-width:690px;margin:0;}
    .hf-assistant-card {min-height:260px;border:1px solid #1F6370;border-radius:22px;padding:26px;background:radial-gradient(circle at 74% 18%,#1B8D8A 0%,#13566A 37%,#102B43 83%);color:white;box-shadow:0 16px 36px rgba(16,43,67,.18);overflow:hidden;position:relative;}
    .hf-assistant-card h2 {color:white;margin:12px 0 8px;}
    .hf-assistant-card p {color:#D8EEF0;line-height:1.45;max-width:360px;}
    .hf-orb {width:78px;height:78px;border-radius:50%;background:radial-gradient(circle at 32% 28%,#D7FFFB 0%,#61E4D7 22%,#148B91 62%,#0A374F 100%);box-shadow:0 0 0 12px rgba(136,245,231,.12),0 0 32px rgba(119,244,229,.6);animation:hf-pulse 3.2s ease-in-out infinite;}
    .hf-status {display:inline-flex;gap:7px;align-items:center;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#C6FFF7;}
    .hf-status:before {content:"";width:8px;height:8px;border-radius:50%;background:#6EE7B7;box-shadow:0 0 12px #6EE7B7;}
    .hf-capabilities {display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 6px;}
    .hf-capabilities span {border:1px solid var(--hf-line);border-radius:999px;padding:6px 10px;font-size:12px;background:#FFF;color:#31556D;}
    @keyframes hf-pulse {0%,100% {transform:scale(1);box-shadow:0 0 0 12px rgba(136,245,231,.12),0 0 24px rgba(119,244,229,.5);}50% {transform:scale(1.07);box-shadow:0 0 0 20px rgba(136,245,231,.04),0 0 42px rgba(119,244,229,.75);}}
    @media (prefers-reduced-motion: reduce) {.hf-orb {animation:none;}}
    </style>''', unsafe_allow_html=True)
