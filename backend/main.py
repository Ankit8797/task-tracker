from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
import mysql.connector
import bcrypt
import jwt
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Task Tracker API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
security = HTTPBearer()

# ─── DB Connection ─────────────────────────────────────────────
def get_db():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "task_tracker")
    )
    try:
        yield conn
    finally:
        conn.close()

# ─── Schemas ───────────────────────────────────────────────────
class UserRegister(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class TaskCreate(BaseModel):
    name: str

class ActivityLog(BaseModel):
    task_name: str
    task_id: Optional[int] = None
    duration_seconds: int
    log_date: str   # YYYY-MM-DD
    started_at: str # ISO datetime
    ended_at: Optional[str] = None

# ─── Auth Helpers ──────────────────────────────────────────────
def create_token(user_id: int, username: str) -> str:
    payload = {"sub": str(user_id), "username": username}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return {"user_id": int(payload["sub"]), "username": payload["username"]}
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ─── Auth Routes ───────────────────────────────────────────────
@app.post("/auth/register", status_code=201)
def register(body: UserRegister, db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT id FROM users WHERE username = %s", (body.username,))
    if cursor.fetchone():
        raise HTTPException(status_code=409, detail="Username already exists")
    hashed = bcrypt.hashpw(body.password.encode(), bcrypt.gensalt()).decode()
    cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (body.username, hashed))
    db.commit()
    user_id = cursor.lastrowid
    return {"token": create_token(user_id, body.username), "username": body.username}

@app.post("/auth/login")
def login(body: UserLogin, db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username = %s", (body.username,))
    user = cursor.fetchone()
    if not user or not bcrypt.checkpw(body.password.encode(), user["password_hash"].encode()):
        raise HTTPException(status_code=401, detail="Wrong password")
    return {"token": create_token(user["id"], user["username"]), "username": user["username"]}

# ─── Task Routes ───────────────────────────────────────────────
@app.get("/tasks")
def get_tasks(user=Depends(verify_token), db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM tasks WHERE user_id = %s ORDER BY created_at DESC", (user["user_id"],))
    return cursor.fetchall()

@app.post("/tasks", status_code=201)
def create_task(body: TaskCreate, user=Depends(verify_token), db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    cursor.execute("INSERT INTO tasks (user_id, name) VALUES (%s, %s)", (user["user_id"], body.name))
    db.commit()
    return {"id": cursor.lastrowid, "name": body.name}

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, user=Depends(verify_token), db=Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("DELETE FROM tasks WHERE id = %s AND user_id = %s", (task_id, user["user_id"]))
    db.commit()
    return {"deleted": cursor.rowcount > 0}

# ─── Activity Routes ───────────────────────────────────────────
@app.post("/activity", status_code=201)
def log_activity(body: ActivityLog, user=Depends(verify_token), db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    
    # Fix: Convert '2026-05-19T08:57:46.260Z' → '2026-05-19 08:57:46'
    def clean_dt(dt_str):
        if not dt_str:
            return None
        return dt_str.replace('T', ' ').replace('Z', '').split('.')[0]
    
    started = clean_dt(body.started_at)
    ended   = clean_dt(body.ended_at)
    
    cursor.execute(
        """INSERT INTO activity_logs 
           (user_id, task_id, task_name, duration_seconds, log_date, started_at, ended_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (user["user_id"], body.task_id, body.task_name, body.duration_seconds,
         body.log_date, started, ended)
    )
    db.commit()
    return {"id": cursor.lastrowid}

@app.get("/activity")
def get_activity(user=Depends(verify_token), db=Depends(get_db)):
    cursor = db.cursor(dictionary=True)
    cursor.execute(
        """SELECT log_date, task_name, task_id,
                  SUM(duration_seconds) as total_seconds,
                  COUNT(*) as sessions
           FROM activity_logs
           WHERE user_id = %s
           GROUP BY log_date, task_name, task_id
           ORDER BY log_date DESC""",
        (user["user_id"],)
    )
    rows = cursor.fetchall()
    # Group by date
    calendar = {}
    for row in rows:
        d = str(row["log_date"])
        if d not in calendar:
            calendar[d] = []
        calendar[d].append({
            "task_name": row["task_name"],
            "task_id": row["task_id"],
            "total_seconds": row["total_seconds"],
            "sessions": row["sessions"]
        })
    return calendar

@app.get("/health")
def health():
    return {"status": "ok"}
