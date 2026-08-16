import os, shutil
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from io import BytesIO
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text
from .database import Base, engine, get_db
from .models import Document, FamilyMember, Guideline, NotificationPreference, OfficialNews, Profile, SavedScheme, Scheme, SchemeUpdate, TrackedApplication, User
from .schemas import ApplicationTrackIn, ChatIn, FamilyMemberIn, LoginIn, NotificationPreferenceIn, ProfileIn, RegisterIn
from .core.security import create_token, current_user, hash_password, verify_password
from .seed import seed_schemes
from .settings import settings
from .ocr.extractor import extract_text
from .rag_pipeline import answer_from_official_sources, index_official_source, retrieve_answer, summarize
from .middleware import audit_log
from .agents.profile_agent import analyse
from .agents.recommendation_agent import recommend_for_user
from .agents.chatbot_agent import respond
from .agents.application_agent import next_action
from fastapi.security import OAuth2PasswordRequestForm
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Small SQLite migration for users who already created a local demo database.
    if engine.dialect.name == "sqlite":
        def add_column_if_missing(connection, table, column, definition):
            columns = {item["name"] for item in inspect(engine).get_columns(table)}
            if column not in columns:
                connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}"))
        with engine.begin() as connection:
            add_column_if_missing(connection, "profiles", "district", "VARCHAR(100)")
            add_column_if_missing(connection, "profiles", "city", "VARCHAR(100)")
            add_column_if_missing(connection, "profiles", "tehsil", "VARCHAR(100)")
            add_column_if_missing(connection, "profiles", "pincode", "VARCHAR(10)")
            add_column_if_missing(connection, "family_members", "state", "VARCHAR(100)")
            add_column_if_missing(connection, "family_members", "district", "VARCHAR(100)")
            add_column_if_missing(connection, "tracked_applications", "reference_number", "VARCHAR(120)")
            add_column_if_missing(connection, "tracked_applications", "updated_at", "DATETIME")
    with __import__('backend.database', fromlist=['SessionLocal']).SessionLocal() as db:
        seed_schemes(db)
        for scheme in db.query(Scheme).all():
            index_official_source(f"{scheme.name}. {scheme.description}. Benefits: {scheme.benefits}. Eligibility: {scheme.eligibility}. Documents: {scheme.documents}. {scheme.guideline_summary}", scheme.official_url, {"scheme_id":scheme.id, "type":"scheme"})
        for guideline in db.query(Guideline).all(): index_official_source(guideline.extracted_text, guideline.official_url, {"guideline_id":guideline.id, "type":"guideline"})
    os.makedirs(settings.upload_dir, exist_ok=True)
    yield

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:8501"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.middleware("http")(audit_log)

@app.get("/")
def root(): return {"message":"AI Government Scheme Assistant API", "docs":"/docs"}

@app.get("/health")
def health(): return {"status":"healthy", "service":"scheme-sathi"}

@app.post("/api/auth/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first(): raise HTTPException(409, "Email already registered")
    user = User(name=data.name, email=data.email, hashed_password=hash_password(data.password)); db.add(user); db.commit(); db.refresh(user)
    return {"access_token": create_token(user.id), "token_type":"bearer", "user":{"name":user.name,"email":user.email}}

@app.post("/api/auth/login")
def login(
    data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == data.username).first()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")

    return {
        "access_token": create_token(user.id),
        "token_type": "bearer",
        "user": {
            "name": user.name,
            "email": user.email
        }
    }
@app.get("/api/profile")
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.query(Profile).filter(Profile.user_id == user.id).first()
    return {"name":user.name, "email":user.email, "profile": {c.name:getattr(p,c.name) for c in Profile.__table__.columns if c.name not in ('id','user_id')} if p else None, "agent_analysis":analyse(p)}

@app.put("/api/profile")
def save_profile(data: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.query(Profile).filter(Profile.user_id == user.id).first()
    if not p: p = Profile(user_id=user.id); db.add(p)
    for key, value in data.model_dump().items(): setattr(p, key, value)
    db.commit(); return {"message":"Profile saved successfully"}

@app.get("/api/schemes")
def schemes(db: Session = Depends(get_db)):
    return [{"id":s.id,"name":s.name,"ministry":s.ministry,"description":s.description,"benefits":s.benefits,"official_url":s.official_url,"helpline":s.helpline,"deadline":s.deadline,"documents":s.documents,"guideline_summary":s.guideline_summary} for s in db.query(Scheme).all()]

@app.get("/api/updates")
def official_updates(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"title":u.title,"published_on":u.published_on,"audience":u.audience,"simple_summary":u.simple_summary,"action":u.action,"official_url":u.official_url} for u in db.query(SchemeUpdate).order_by(SchemeUpdate.id.desc())]

@app.get("/api/news")
def scheme_news(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"title":n.title,"published_on":n.published_on,"audience":n.audience,"summary":n.summary,"dates":n.dates,"requirements":n.requirements,"official_url":n.official_url} for n in db.query(OfficialNews).order_by(OfficialNews.id.desc())]

@app.get("/api/recommendations")
def recommendations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    return [{"id":x["scheme"].id,"name":x["scheme"].name,"benefits":x["scheme"].benefits,"reason":x["reason"],"status":x["status"],"score":x["score"],"missing_fields":x["missing_fields"],"documents":x["scheme"].documents,"official_url":x["scheme"].official_url,"helpline":x["scheme"].helpline,"summary":x["scheme"].guideline_summary} for x in recommend_for_user(profile, db.query(Scheme).all())]

@app.post("/api/chat")
def chat(data: ChatIn, user: User = Depends(current_user)):
    return respond(data.message, data.language)

@app.get("/api/monitor")
def monitor(user: User = Depends(current_user), db: Session = Depends(get_db)):
    from .agents.monitoring_agent import scan
    return scan(db.query(Scheme).all())

@app.get("/api/application-report/{scheme_id}")
def application_report(scheme_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    scheme = db.get(Scheme, scheme_id)
    if not scheme: raise HTTPException(404, "Scheme not found")
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    return next_action(profile, scheme, db.query(Document).filter(Document.user_id == user.id).all())

@app.get("/api/eligibility-quiz/{scheme_id}")
def eligibility_quiz(scheme_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    scheme = db.get(Scheme, scheme_id); profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    if not scheme: raise HTTPException(404, "Scheme not found")
    missing = [key for key in ("age", "state", "district", "annual_income", "occupation") if not profile or not getattr(profile, key, None)]
    return {"scheme":scheme.name,"questions":[f"Please confirm your {field.replace('_',' ')}." for field in missing],"result":"Complete these details for a better eligibility check." if missing else "Profile information is ready for a preliminary check.","official_url":scheme.official_url}

@app.get("/api/document-score/{scheme_id}")
def document_score(scheme_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    scheme = db.get(Scheme, scheme_id)
    if not scheme: raise HTTPException(404, "Scheme not found")
    uploaded = [d.document_type.lower() for d in db.query(Document).filter(Document.user_id == user.id)]
    ready = [item for item in scheme.documents if any(item.lower() in u or u in item.lower() for u in uploaded)]
    return {"scheme":scheme.name,"score":round(100*len(ready)/len(scheme.documents)) if scheme.documents else 100,"ready":ready,"missing":[x for x in scheme.documents if x not in ready]}

@app.get("/api/calendar")
def calendar(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"title":s.name,"date":s.deadline,"type":"scheme deadline","official_url":s.official_url} for s in db.query(Scheme).all()] + [{"title":n.title,"date":n.dates,"type":"upcoming form/news","official_url":n.official_url} for n in db.query(OfficialNews).all()]

@app.get("/api/help/csc")
def csc_help(user: User = Depends(current_user)):
    return {"message":"If you need in-person help, use the official CSC locator. Do not share OTP/PIN with anyone.","official_url":"https://locator.csccloud.in/"}

@app.get("/api/safe-link")
def safe_link(url: str, user: User = Depends(current_user)):
    allowed = (".gov.in", ".nic.in", "india.gov.in", "scholarships.gov.in", "pmkisan.gov.in", "pmfby.gov.in")
    return {"url":url,"safe":url.startswith("https://") and any(domain in url.lower() for domain in allowed),"warning":"Open only verified official HTTPS links. Never share OTP, PIN or passwords."}

@app.post("/api/family")
def add_family(data: FamilyMemberIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member = FamilyMember(user_id=user.id, **data.model_dump()); db.add(member); db.commit(); db.refresh(member)
    return {"id":member.id,"message":"Family member saved"}

@app.get("/api/family")
def family(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id":m.id,"name":m.name,"relation":m.relation,"age":m.age,"state":m.state,"district":m.district} for m in db.query(FamilyMember).filter(FamilyMember.user_id == user.id)]

@app.post("/api/applications/track")
def track_application(data: ApplicationTrackIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = TrackedApplication(user_id=user.id, **data.model_dump()); db.add(item); db.commit(); return {"message":"Application tracking saved"}

@app.get("/api/applications/track")
def tracked_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"scheme":db.get(Scheme,x.scheme_id).name,"reference_number":x.reference_number,"status":x.status,"updated_at":x.updated_at} for x in db.query(TrackedApplication).filter(TrackedApplication.user_id == user.id)]

@app.post("/api/documents/upload")
def upload(
    document_type: str,
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):
    # Create upload folder if not exists
    os.makedirs(settings.upload_dir, exist_ok=True)

    # Safe filename
    safe_name = f"{user.id}_{file.filename}".replace("/", "_").replace("\\", "_")
    file_path = os.path.join(settings.upload_dir, safe_name)

    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # OCR
    extracted_data = {}
    try:
        text = extract_text(file_path)
        extracted_data = {"document_type": document_type, "text_detected": bool(text)}
    except Exception as e:
        extracted_data = {"error": str(e)}

    # Save in database
    doc = Document(
        user_id=user.id,
        document_type=document_type,
        filename=safe_name,
        extracted_data=extracted_data
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)

    return {
        "message": "Document uploaded successfully",
        "id": doc.id,
        "filename": doc.filename,
        "extracted_data": extracted_data
    }
@app.get("/api/documents")
def get_documents(
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):
    docs = db.query(Document).filter(
        Document.user_id == user.id
    ).all()

    return [
        {
            "id": d.id,
            "document_type": d.document_type,
            "filename": d.filename,
            "extracted_data": d.extracted_data or {}
        }
        for d in docs
    ]
@app.get("/api/debug/profile")
def debug_profile(
    user: User = Depends(current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()

    if not profile:
        return {"profile": None}

    return {
        c.name: getattr(profile, c.name)
        for c in Profile.__table__.columns
    }


def is_official_source(url: str) -> bool:
    """Allow guideline sources only from HTTPS government domains."""
    source = (url or "").strip().lower()
    return source.startswith("https://") and any(domain in source for domain in (".gov.in", ".nic.in", "india.gov.in"))


@app.post("/api/guidelines/upload")
def upload_guideline(
    title: str,
    official_url: str,
    file: UploadFile = File(...),
    scheme_id: int | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not is_official_source(official_url):
        raise HTTPException(400, "Use a verified HTTPS government or NIC source URL.")
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF guideline files are accepted.")
    data = file.file.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, "PDF must be smaller than 10 MB.")
    try:
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(data))
        extracted = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    except Exception as error:
        raise HTTPException(400, f"Could not read this PDF: {error}")
    if not extracted:
        raise HTTPException(400, "No readable text found. Upload a text-based official PDF.")
    safe_filename = os.path.basename(file.filename).replace(" ", "_")
    item = Guideline(scheme_id=scheme_id, title=title.strip() or safe_filename, official_url=official_url, filename=safe_filename, extracted_text=extracted, summary=summarize(extracted, 900))
    db.add(item); db.commit(); db.refresh(item)
    index_official_source(extracted, official_url, {"guideline_id": item.id, "type": "guideline"})
    return {"id": item.id, "title": item.title, "summary": item.summary, "official_url": item.official_url, "pages": len(reader.pages)}


@app.get("/api/guidelines")
def guidelines(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": item.id, "title": item.title, "summary": item.summary, "official_url": item.official_url} for item in db.query(Guideline).order_by(Guideline.id.desc()).all()]


@app.get("/api/portal-preparation/{scheme_id}")
def portal_preparation(scheme_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    scheme = db.get(Scheme, scheme_id)
    if not scheme: raise HTTPException(404, "Scheme not found")
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    report = next_action(profile, scheme, db.query(Document).filter(Document.user_id == user.id).all())
    fields = {} if not profile else {"name": user.name, "state": profile.state, "district": profile.district, "annual_income": profile.annual_income, "occupation": profile.occupation, "education_level": profile.education_level}
    return {"scheme": scheme.name, "official_url": scheme.official_url, "safe_profile_fields": {key:value for key,value in fields.items() if value}, "readiness": report, "citizen_actions": ["Review every pre-filled field on the official portal.", "Upload only documents requested by that portal.", "Complete login, OTP and CAPTCHA yourself.", "Review and submit the final application yourself."], "note": "Automated document upload is not attempted because portal workflows differ and may require consent, OTP or CAPTCHA."}


@app.get("/api/notifications/preferences")
def get_notification_preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    return {"email_enabled": item.email_enabled, "sms_enabled": item.sms_enabled, "phone": item.phone} if item else {"email_enabled": True, "sms_enabled": False, "phone": None}


@app.put("/api/notifications/preferences")
def save_notification_preferences(data: NotificationPreferenceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    if not item:
        item = NotificationPreference(user_id=user.id); db.add(item)
    item.email_enabled, item.sms_enabled, item.phone = data.email_enabled, data.sms_enabled, data.phone
    db.commit()
    return {"message": "Notification preferences saved."}


@app.post("/api/voice/transcribe")
def transcribe_voice(file: UploadFile = File(...), user: User = Depends(current_user)):
    """Optional speech-to-text. It is enabled only when an OpenAI API key is configured."""
    if not settings.openai_api_key:
        raise HTTPException(503, "Voice transcription needs OPENAI_API_KEY in the .env file.")
    audio = file.file.read()
    if not audio or len(audio) > 25 * 1024 * 1024:
        raise HTTPException(400, "Upload a non-empty audio file smaller than 25 MB.")
    try:
        from openai import OpenAI
        stream = BytesIO(audio)
        stream.name = file.filename or "voice.webm"
        result = OpenAI(api_key=settings.openai_api_key).audio.transcriptions.create(model="gpt-4o-mini-transcribe", file=stream)
        return {"text": result.text}
    except Exception as error:
        raise HTTPException(502, f"Voice transcription failed: {error}")


@app.post("/api/schemes/{scheme_id}/save")
def save_scheme(scheme_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Scheme, scheme_id): raise HTTPException(404, "Scheme not found")
    item = db.query(SavedScheme).filter(SavedScheme.user_id == user.id, SavedScheme.scheme_id == scheme_id).first()
    if not item:
        db.add(SavedScheme(user_id=user.id, scheme_id=scheme_id)); db.commit()
    return {"message": "Scheme saved to your shortlist."}


@app.get("/api/schemes/saved/list")
def saved_schemes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.query(SavedScheme).filter(SavedScheme.user_id == user.id).order_by(SavedScheme.id.desc()).all()
    return [{"id": scheme.id, "name": scheme.name, "benefits": scheme.benefits, "official_url": scheme.official_url, "deadline": scheme.deadline} for item in items if (scheme := db.get(Scheme, item.scheme_id))]
