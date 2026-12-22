import os
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify, session, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()
app=Flask(__name__, static_folder="dist", static_url_path="")
app.config["SECRET_KEY"]=os.getenv("SECRET_KEY","change-this-secret-before-deployment")
db_url=os.getenv("DATABASE_URL","")
if not db_url:
    user=os.getenv("DB_USER","root"); password=os.getenv("DB_PASSWORD","")
    host=os.getenv("DB_HOST","localhost"); port=os.getenv("DB_PORT","3306")
    name=os.getenv("DB_NAME","studymate")
    db_url=f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}"
app.config["SQLALCHEMY_DATABASE_URI"]=db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"]=False
app.config["SESSION_COOKIE_HTTPONLY"]=True
app.config["SESSION_COOKIE_SAMESITE"] = "None"
app.config["SESSION_COOKIE_SECURE"] = False
db=SQLAlchemy(app)
CORS(
    app,
    supports_credentials=True,
    origins=["https://studymate-frontend-ktd1.onrender.com"]
)

class User(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    email=db.Column(db.String(150),unique=True,nullable=False,index=True)
    password_hash=db.Column(db.String(255),nullable=False)
    role=db.Column(db.String(20),default="student",nullable=False)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

class PlannerItem(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False,index=True)
    kind=db.Column(db.String(30),nullable=False) # study, exam, assignment, note, goal
    title=db.Column(db.String(200),nullable=False)
    subject=db.Column(db.String(150),default="")
    details=db.Column(db.Text,default="")
    due_date=db.Column(db.String(10),default="")
    due_time=db.Column(db.String(5),default="")
    duration=db.Column(db.Integer,default=0)
    priority=db.Column(db.String(20),default="Medium")
    completed=db.Column(db.Boolean,default=False)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

def current_user():
    uid=session.get("user_id")
    return db.session.get(User,uid) if uid else None

def login_required(fn):
    @wraps(fn)
    def wrapped(*args,**kwargs):
        if not current_user(): return jsonify(error="Please log in"),401
        return fn(*args,**kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args,**kwargs):
        u=current_user()
        if not u: return jsonify(error="Please log in"),401
        if u.role!="admin": return jsonify(error="Administrator access required"),403
        return fn(*args,**kwargs)
    return wrapped

def user_json(u):
    return {"id":u.id,"name":u.name,"email":u.email,"role":u.role,"created_at":u.created_at.isoformat()}

def item_json(x):
    return {"id":x.id,"kind":x.kind,"title":x.title,"subject":x.subject,"details":x.details,
            "due_date":x.due_date,"due_time":x.due_time,"duration":x.duration,
            "priority":x.priority,"completed":x.completed,"created_at":x.created_at.isoformat()}

@app.get("/")
def index():
    return send_from_directory("dist", "index.html")

@app.post("/api/register")
def register():
    data=request.get_json(silent=True) or {}
    name=str(data.get("name","")).strip(); email=str(data.get("email","")).strip().lower()
    password=str(data.get("password",""))
    if not name or not email or len(password)<8:
        return jsonify(error="Enter your name, a valid email and a password with at least 8 characters."),400
    if User.query.filter_by(email=email).first(): return jsonify(error="An account with this email already exists."),409
    u=User(name=name,email=email,password_hash=generate_password_hash(password),role="student")
    db.session.add(u); db.session.commit()
    session["user_id"]=u.id
    return jsonify(user=user_json(u)),201

@app.post("/api/login")
def login():
    data=request.get_json(silent=True) or {}
    email=str(data.get("email","")).strip().lower(); password=str(data.get("password",""))
    u=User.query.filter_by(email=email).first()
    if not u or not check_password_hash(u.password_hash,password): return jsonify(error="Incorrect email or password."),401
    session.clear(); session["user_id"]=u.id
    return jsonify(user=user_json(u))

@app.post("/api/logout")
@login_required
def logout():
    session.clear(); return jsonify(ok=True)

@app.get("/api/me")
def me():
    u=current_user()
    return jsonify(user=user_json(u) if u else None)

@app.route("/api/items",methods=["GET","POST"])
@login_required
def items():
    u=current_user()
    if request.method=="GET":
        return jsonify(items=[item_json(x) for x in PlannerItem.query.filter_by(user_id=u.id).order_by(PlannerItem.created_at.desc()).all()])
    d=request.get_json(silent=True) or {}
    kind=str(d.get("kind","")); title=str(d.get("title","")).strip()
    if kind not in {"study","exam","assignment","note","goal"} or not title: return jsonify(error="A valid item type and title are required."),400
    x=PlannerItem(user_id=u.id,kind=kind,title=title,subject=str(d.get("subject",""))[:150],
        details=str(d.get("details","")),due_date=str(d.get("due_date",""))[:10],
        due_time=str(d.get("due_time",""))[:5],duration=max(0,int(d.get("duration",0) or 0)),
        priority=str(d.get("priority","Medium")),completed=bool(d.get("completed",False)))
    db.session.add(x); db.session.commit()
    return jsonify(item=item_json(x)),201

@app.patch("/api/items/<int:item_id>")
@login_required
def update_item(item_id):
    u=current_user(); x=PlannerItem.query.filter_by(id=item_id,user_id=u.id).first_or_404()
    d=request.get_json(silent=True) or {}
    for field in ["title","subject","details","due_date","due_time","priority","completed"]:
        if field in d: setattr(x,field,d[field])
    if "duration" in d: x.duration=max(0,int(d["duration"] or 0))
    db.session.commit(); return jsonify(item=item_json(x))

@app.delete("/api/items/<int:item_id>")
@login_required
def delete_item(item_id):
    u=current_user(); x=PlannerItem.query.filter_by(id=item_id,user_id=u.id).first_or_404()
    db.session.delete(x); db.session.commit(); return jsonify(ok=True)

@app.get("/api/admin/overview")
@admin_required
def admin_overview():
    return jsonify(total_students=User.query.filter_by(role="student").count(),
        total_items=PlannerItem.query.count(),
        users=[{**user_json(u),"item_count":PlannerItem.query.filter_by(user_id=u.id).count()}
               for u in User.query.order_by(User.created_at.desc()).all()])

@app.get("/api/admin/users/<int:user_id>/items")
@admin_required
def admin_user_items(user_id):
    if not db.session.get(User,user_id): return jsonify(error="Student not found"),404
    return jsonify(items=[item_json(x) for x in PlannerItem.query.filter_by(user_id=user_id).all()])

@app.get("/health")
def health(): return jsonify(status="ok")

@app.cli.command("create-admin")
def create_admin():
    """Create an admin account using ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD environment variables."""
    name=os.getenv("ADMIN_NAME","Administrator")
    email=os.getenv("ADMIN_EMAIL","admin@example.com").lower()
    password=os.getenv("ADMIN_PASSWORD","")
    if len(password)<12:
        print("Set ADMIN_PASSWORD to at least 12 characters before running this command."); return
    if User.query.filter_by(email=email).first():
        print("That email already exists."); return
    db.session.add(User(name=name,email=email,password_hash=generate_password_hash(password),role="admin"))
    db.session.commit(); print("Admin account created.")

with app.app_context():
    db.create_all()

if __name__=="__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=False)
