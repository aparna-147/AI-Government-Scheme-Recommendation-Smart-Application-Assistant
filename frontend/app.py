import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Scheme Sathi", page_icon="🇮🇳", layout="wide")
st.markdown("""<style>.block-container{max-width:1120px}.hero{padding:20px;border-radius:16px;color:#fff;background:linear-gradient(120deg,#083b7a,#00796b);margin-bottom:16px}.card{border:1px solid #dce6ed;border-left:5px solid #00796b;border-radius:12px;padding:14px;margin:12px 0}.step{padding:7px 0;border-bottom:1px solid #e8eef2}</style>""", unsafe_allow_html=True)
for k,v in {"token":"","matches":[],"selected_scheme":None,"chat":[],"compare":[]}.items():
    if k not in st.session_state: st.session_state[k]=v
api=st.sidebar.text_input("API server", "http://127.0.0.1:8000")
def call(method,path,**kwargs):
    headers=kwargs.pop("headers",{})
    if st.session_state.token: headers["Authorization"]="Bearer "+st.session_state.token
    r=requests.request(method,api+path,headers=headers,timeout=30,**kwargs)
    if not r.ok:
        try: raise RuntimeError(r.json().get("detail",r.text))
        except ValueError: raise RuntimeError(r.text)
    return r.json()
def login():
    st.markdown('<div class="hero"><h1>🇮🇳 Scheme Sathi</h1><p>Official government-scheme discovery and application readiness assistant</p></div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        st.subheader("Login")
        with st.form("login"):
            email=st.text_input("Email"); password=st.text_input("Password",type="password"); submit=st.form_submit_button("Login",use_container_width=True)
        if submit:
            try: st.session_state.token=call("POST","/api/auth/login",data={"username":email,"password":password})["access_token"];st.rerun()
            except Exception as e: st.error(str(e))
    with b:
        st.subheader("Create account")
        with st.form("register"):
            name=st.text_input("Full name"); email=st.text_input("Email",key="re"); password=st.text_input("Password",type="password",key="rp"); submit=st.form_submit_button("Create account",use_container_width=True)
        if submit:
            try: st.session_state.token=call("POST","/api/auth/register",json={"name":name,"email":email,"password":password})["access_token"];st.rerun()
            except Exception as e: st.error(str(e))
    st.info("Never share OTP, PIN, bank password or portal password. Final submission is always done by the citizen.")
if not st.session_state.token: login();st.stop()
try: account=call("GET","/api/profile")
except Exception as e: st.error("API connection problem: "+str(e));st.stop()
profile=account.get("profile") or {}; profile_ready=bool(profile.get("age") and profile.get("state") and profile.get("annual_income") is not None)
st.sidebar.success("Citizen: "+account["name"])
if st.sidebar.button("Logout",use_container_width=True):st.session_state.token="";st.rerun()
st.sidebar.subheader("Guided application")
steps=["1. My profile","2. Documents & OCR","3. Eligible schemes","4. Official application","5. Updates, PDF & Help"]
for i,label in enumerate(steps,1):
    mark="✅" if (i==1 and profile_ready) or (i==2 and st.session_state.selected_scheme) or (i==3 and st.session_state.matches) else "○"
    st.sidebar.markdown(f"{mark} {label}")
page=st.sidebar.radio("Go to step",steps,label_visibility="collapsed")
st.markdown(f'<div class="hero"><h2>Welcome, {account["name"]}</h2><p>Profile → documents → verified recommendations → official portal</p></div>',unsafe_allow_html=True)

if page==steps[0]:
    st.header("Step 1 — Build your eligibility profile")
    st.caption("The system asks only the information needed to give better preliminary matches.")
    x,y,z=st.columns(3)
    if x.button("Demo student profile"): profile.update({"age":19,"state":"Delhi","annual_income":180000,"occupation":"student","is_student":True,"is_farmer":False})
    if y.button("Demo farmer profile"): profile.update({"age":38,"state":"Uttar Pradesh","annual_income":180000,"occupation":"farmer","is_student":False,"is_farmer":True})
    if z.button("Demo artisan profile"): profile.update({"age":30,"state":"Rajasthan","annual_income":220000,"occupation":"tailor artisan","is_student":False,"is_farmer":False})
    with st.form("profile"):
        a,b,c=st.columns(3); age=a.number_input("Age",0,120,int(profile.get("age") or 0)); state=b.text_input("State",profile.get("state") or ""); district=c.text_input("District",profile.get("district") or "")
        income=a.number_input("Annual income (₹)",0,value=int(profile.get("annual_income") or 0)); occupation=b.text_input("Occupation",profile.get("occupation") or ""); category=c.selectbox("Category",["","General","OBC","SC","ST","EWS"],index=0)
        student=a.checkbox("Student",bool(profile.get("is_student"))); farmer=b.checkbox("Farmer",bool(profile.get("is_farmer"))); disability=c.number_input("Disability % (if applicable)",0,100,value=int(profile.get("disability_percent") or 0))
        if st.form_submit_button("Save profile & continue",use_container_width=True):
            try: call("PUT","/api/profile",json={"age":age or None,"state":state or None,"district":district or None,"annual_income":income if income else None,"occupation":occupation or None,"category":category or None,"is_student":student,"is_farmer":farmer,"disability_percent":disability or None});st.success("Step 1 complete. Go to Step 2.")
            except Exception as e: st.error(str(e))

elif page==steps[1]:
    st.header("Step 2 — Documents and OCR readiness")
    st.info("Upload supporting documents once. This app uses their type for the checklist; official portals can still request their own upload and consent.")
    with st.form("document"):
        kind=st.selectbox("Document type",["Aadhaar card","Income certificate","Marksheet","Bank passbook","Caste certificate","Land record","Disability certificate","Other"]); file=st.file_uploader("Select document",type=["pdf","png","jpg","jpeg","txt"]);submit=st.form_submit_button("Upload and check")
    if submit:
        if not file:st.warning("Choose a file first.")
        else:
            try:call("POST","/api/documents/upload?document_type="+kind,files={"file":(file.name,file.getvalue(),file.type)});st.success("Document saved and OCR readiness checked.")
            except Exception as e:st.error(str(e))
    try:
        docs=call("GET","/api/documents")
        if docs:st.dataframe([{"Document":d["document_type"],"File":d["filename"],"OCR text detected":d["extracted_data"].get("text_detected",False)}for d in docs],hide_index=True,use_container_width=True)
        else:st.caption("No uploaded documents yet.")
    except Exception as e:st.error(str(e))

elif page==steps[2]:
    st.header("Step 3 — Your eligible government schemes")
    st.caption("Each result is unique, ranked and includes a transparent reason. The official portal makes the final decision.")
    if st.button("Generate my recommendations",type="primary"):
        try:st.session_state.matches=call("GET","/api/recommendations")
        except Exception as e:st.error(str(e))
    for scheme in st.session_state.matches:
        st.markdown(f'<div class="card"><h3>{scheme["name"]}</h3><b>{scheme.get("status","Possible match")}</b> • Score {scheme.get("score",0)}<br><br>{scheme["benefits"]}<br><br><small>Why: {scheme["reason"]}</small></div>',unsafe_allow_html=True)
        a,b,c=st.columns(3)
        if a.button("Prepare application",key="choose"+str(scheme["id"])):st.session_state.selected_scheme=scheme;st.success("Selected. Continue to Step 4.")
        if b.button("Save shortlist",key="save"+str(scheme["id"])):
            try:call("POST",f"/api/schemes/{scheme['id']}/save");st.toast("Saved to shortlist")
            except Exception as e:st.error(str(e))
        c.link_button("Official website",scheme["official_url"],use_container_width=True)
    if st.session_state.matches:
        compare=st.multiselect("Compare benefits",st.session_state.matches,format_func=lambda x:x["name"],max_selections=3)
        if compare:st.dataframe([{"Scheme":x["name"],"Benefits":x["benefits"],"Reason":x["reason"],"Deadline":x.get("deadline","Check official portal")}for x in compare],hide_index=True,use_container_width=True)

elif page==steps[3]:
    st.header("Step 4 — Official application preparation")
    selected=st.session_state.selected_scheme
    if not selected:st.warning("First select a scheme in Step 3.")
    else:
        try:
            prep=call("GET",f"/api/portal-preparation/{selected['id']}"); readiness=prep["readiness"]
            st.subheader(prep["scheme"]);st.success("Application readiness: "+("Ready" if readiness["ready"] else "Missing documents/details"));st.write("Missing documents:",", ".join(readiness["missing"]) or "None")
            st.write("Safe profile data available for selected-portal assistance:",prep["safe_profile_fields"]);st.warning(readiness["next_action"])
            st.markdown("**Your final steps**")
            for action in prep["citizen_actions"]:st.write("• "+action)
            st.link_button("Open verified official portal",prep["official_url"],type="primary",use_container_width=True)
        except Exception as e:st.error(str(e))

else:
    st.header("Step 5 — Latest updates, PDF summary and help")
    news,guide,help_tab=st.tabs(["Latest news & deadlines","Official guideline PDF","AI chat & voice"])
    with news:
        try:
            for item in call("GET","/api/news"):
                with st.expander(item["title"]):st.write(item["summary"]);st.warning("Dates: "+item["dates"]);st.write("Documents to prepare: "+", ".join(item["requirements"]));st.link_button("Official notice",item["official_url"])
            if st.button("Check official-source monitor"):
                for item in call("GET","/api/monitor"):st.success(item["scheme"]+" — "+item["status"]+" | "+str(item["deadline"]))
        except Exception as e:st.error(str(e))
    with guide:
        st.caption("Upload only an official government/NIC guideline PDF with its source URL.")
        with st.form("guideline"):
            title=st.text_input("Guideline title");url=st.text_input("Official source URL (https://...gov.in or nic.in)");pdf=st.file_uploader("Official PDF",type=["pdf"]);submit=st.form_submit_button("Create plain-language summary")
        if submit:
            if not pdf:st.warning("Select an official PDF.")
            else:
                try:
                    result=call("POST",f"/api/guidelines/upload?title={title}&official_url={url}",files={"file":(pdf.name,pdf.getvalue(),pdf.type)});st.success("Summary created");st.write(result["summary"])
                except Exception as e:st.error(str(e))
        try:
            for item in call("GET","/api/guidelines"):
                with st.expander(item["title"]):
                    st.write(item["summary"])
                    st.link_button("Official source",item["official_url"])
        except Exception as e:st.error(str(e))
    with help_tab:
        language=st.radio("Language",["English","Hindi"],horizontal=True)
        for item in st.session_state.chat:
            with st.chat_message(item["role"]):st.write(item["content"])
        question=st.chat_input("Ask about a scheme, document or uploaded guideline")
        if question:
            st.session_state.chat.append({"role":"user","content":question})
            try:r=call("POST","/api/chat",json={"message":question,"language":"hi" if language=="Hindi" else "en"});answer=r.get("answer","")
            except Exception as e:answer="Unable to answer: "+str(e)
            st.session_state.chat.append({"role":"assistant","content":answer});st.rerun()
        if st.session_state.chat and st.button("Read latest answer aloud"):
            text=st.session_state.chat[-1]["content"].replace("'"," ")
            components.html(f"<script>speechSynthesis.speak(new SpeechSynthesisUtterance('{text}'));</script>",height=0)
        if hasattr(st,"audio_input"):
            audio=st.audio_input("Ask by voice (requires OPENAI_API_KEY)")
            if audio and st.button("Transcribe voice question"):
                try:st.info(call("POST","/api/voice/transcribe",files={"file":(audio.name,audio.getvalue(),audio.type)})["text"])
                except Exception as e:st.warning(str(e))
