
import streamlit as st, json, os, random, math, time, hashlib

APP_NAME = "CalmPath"
DATA_DIR = os.path.dirname(__file__)
CONTENT_PATH = os.path.join(DATA_DIR, "content.json")
PROFILE_PATH = os.path.join(DATA_DIR, "profile.json")

def load_content():
    with open(CONTENT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def load_profile():
    if os.path.exists(PROFILE_PATH):
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_profile(p):
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)

def gen_handle():
    adj = ["Ferocious","Calm","Bright","Gentle","Brave","Curious","Steady","Kind","Quiet","Radiant","Swift","Witty"]
    ani = ["Penguin","Otter","Hawk","Dolphin","Panda","Tiger","Koala","Falcon","Fox","Seal","Heron","Lynx"]
    return random.choice(adj) + " " + random.choice(ani)

def crisis_detect(text, tags):
    risky = {"suicide","kill myself","self harm","self-harm","hurt myself","ending it","abuse","assault"}
    t = (text or "").lower()
    if any(k in t for k in risky):
        return True
    flagged = {"suicide","self harm","abuse"}
    if any(x in flagged for x in tags):
        return True
    return False

def score_item(item, tags, age_bracket, prefs):
    if age_bracket == "13-15" and item.get("age_range") == "16-17":
        return -1e9
    match = len(set(item.get("tags", [])) & set(tags))
    pref_mod = 0.5 if prefs.get("pref_modality")==item.get("modality") else 0
    minutes_ok = 1.0 if item.get("minutes",5) <= prefs.get("max_minutes",10) else 0.2
    return match*2 + pref_mod + minutes_ok*0.3

def recommend(content, tags, age_bracket, prefs):
    items = content["items"]
    scored = [(score_item(it, tags, age_bracket, prefs), it) for it in items]
    scored = [x for x in scored if x[0] > -1e5]
    scored.sort(key=lambda x: x[0], reverse=True)
    uniq = []
    seen = set()
    for s,it in scored:
        if it["id"] in seen:
            continue
        uniq.append((s,it))
        seen.add(it["id"])
    return [it for _,it in uniq[:3]]

def init_profile():
    p = load_profile()
    if not p.get("user_id"):
        p["user_id"] = hashlib.sha256(str(random.random()).encode()).hexdigest()[:16]
        p["handle"] = gen_handle()
        p["age_bracket"] = "16-17"
        p["pref_modality"] = "text"
        p["max_minutes"] = 10
        p["created_at"] = time.time()
        p["tag_scores"] = {}
        save_profile(p)
    return p

def update_profile_after(tags, helpful, modality):
    p = load_profile()
    for t in tags:
        prev = p["tag_scores"].get(t, 0.0)
        p["tag_scores"][t] = 0.85*prev + 0.15
    if helpful:
        p["pref_modality"] = modality or p.get("pref_modality","text")
    save_profile(p)

st.set_page_config(page_title="CalmPath", page_icon="🧭", layout="centered")
content = load_content()
profile = init_profile()

st.title("CalmPath")
st.caption("This app shares supportive, clinician‑approved self‑help resources. It is educational and not a diagnosis or a substitute for professional care. If you are in crisis, call or text 988 (US).")

st.subheader("Welcome back, " + profile["handle"])
age = st.radio("Age bracket", ["13-15","16-17"], index=1 if profile.get("age_bracket","16-17")=="16-17" else 0, horizontal=True)
profile["age_bracket"] = age
pref_modality = st.selectbox("Prefer to see", ["text","audio","worksheet"], index=["text","audio","worksheet"].index(profile.get("pref_modality","text")))
profile["pref_modality"] = pref_modality
max_minutes = st.slider("How much time do you have today?", 3, 20, int(profile.get("max_minutes",10)))
profile["max_minutes"] = max_minutes
save_profile(profile)

st.subheader("What fits today?")
tags = st.multiselect("Choose 3–10", content["buzzwords"], max_selections=10)
background = st.text_area("Add a sentence if you want (optional)")

if st.button("Get plan"):
    if crisis_detect(background, tags):
        st.error("It looks like you may need immediate support. In the US, call or text 988, or tap to open a crisis resource. Consider reaching out to a trusted adult.")
        st.stop()
    prefs = {"pref_modality": profile.get("pref_modality","text"), "max_minutes": profile.get("max_minutes",10)}
    recs = recommend(content, tags, profile["age_bracket"], prefs)
    if not recs:
        st.info("No perfect match. Here are a few safe starters.")
        recs = content["items"][:2]
    st.subheader("Your plan")
    for it in recs:
        with st.container(border=True):
            st.markdown("**"+it["title"]+"**")
            st.caption(it["summary"])
            st.write("Modality:", it["modality"], " • Minutes:", it.get("minutes",5))
            helpful = st.radio("Was this helpful?", ["Not yet","Helpful"], key="h_"+it["id"], horizontal=True, index=0)
            if st.button("Save feedback for "+it["id"], key="s_"+it["id"]):
                update_profile_after(tags, helpful=="Helpful", it["modality"])
                st.success("Feedback saved.")
