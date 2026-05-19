# ⏱ FocusTrack — Task Time Tracker

A full-stack task tracking web app with FastAPI backend, MySQL database, Docker deployment, and CI/CD via Jenkins & GitHub Actions.

---

## 📁 Project Structure

```
tracker/
├── frontend/
│   └── index.html          # Single-page app (HTML + CSS + JS)
├── backend/
│   ├── main.py             # FastAPI application
│   ├── schema.sql          # MySQL database schema
│   ├── requirements.txt    # Python dependencies
│   ├── Dockerfile          # Backend container
│   └── .env.example        # Environment variable template
├── .github/
│   └── workflows/
│       └── ci-cd.yml       # GitHub Actions pipeline
├── Jenkinsfile             # Jenkins CI/CD pipeline
├── docker-compose.yml      # Full-stack local/prod setup
└── README.md
```

---

## 🚀 Quick Start (Local Development)

### Prerequisites
- Python 3.11+
- MySQL 8.0+
- Node.js (optional, for tooling)

### 1. Database Setup
```bash
mysql -u root -p < backend/schema.sql
```

### 2. Backend Setup
```bash
cd backend
cp .env.example .env
# Edit .env with your DB credentials and JWT secret
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 3. Frontend
Open `frontend/index.html` in a browser, or serve with:
```bash
npx serve frontend/
```
Update the `API` constant in `index.html` to match your backend URL.

### 4. Docker (All-in-one)
```bash
cp backend/.env.example .env
# Edit .env
docker-compose up --build
```
- Frontend: http://localhost:80
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## 🔌 API Endpoints

| Method | Endpoint          | Auth | Description               |
|--------|-------------------|------|---------------------------|
| POST   | /auth/register    | No   | Register new user         |
| POST   | /auth/login       | No   | Login, get JWT token      |
| GET    | /tasks            | Yes  | List user's tasks         |
| POST   | /tasks            | Yes  | Create a task             |
| DELETE | /tasks/{id}       | Yes  | Delete a task             |
| POST   | /activity         | Yes  | Log a timed session       |
| GET    | /activity         | Yes  | Get activity calendar     |
| GET    | /health           | No   | Health check              |

---

## ☁️ AWS Infrastructure Setup

### Services Used
| Service | Purpose |
|---------|---------|
| EC2 (t3.small) | App server (backend + nginx) |
| RDS MySQL | Managed database |
| S3 | Frontend static files & build artifacts |
| ECR | Docker image registry |
| IAM | Least-privilege roles |
| VPC | Network isolation |
| Security Groups | Port-level firewall |
| Application Load Balancer | HTTPS termination, HA |
| Auto Scaling Group | Scale EC2 on load |

### EC2 Security Group Rules
```
Inbound:
  Port 80   (HTTP)   — 0.0.0.0/0
  Port 443  (HTTPS)  — 0.0.0.0/0
  Port 22   (SSH)    — your-IP/32 only
  Port 8000 (API)    — VPC CIDR only

Outbound:
  All traffic — 0.0.0.0/0
```

### IAM Least-Privilege Policy (EC2 Role)
```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["ecr:GetDownloadUrlForLayer","ecr:BatchGetImage","ecr:GetAuthorizationToken"], "Resource": "*" },
    { "Effect": "Allow", "Action": ["s3:GetObject","s3:PutObject"], "Resource": "arn:aws:s3:::your-bucket/*" }
  ]
}
```

### Deployment Steps
```bash
# 1. Provision EC2 (Ubuntu 22.04, t3.small)
# 2. Install Docker & docker-compose
sudo apt update && sudo apt install -y docker.io docker-compose awscli

# 3. Clone repo
git clone https://github.com/your-org/task-tracker /opt/task-tracker

# 4. Set secrets
cd /opt/task-tracker
cp backend/.env.example .env && nano .env

# 5. Start
docker-compose up -d
```

---

## 🔧 CI/CD Pipeline (Jenkins)

### Pipeline Stages
```
Checkout → Lint → Test → Build Docker → Archive to S3 → Deploy (Staging/Prod)
```

### Jenkins Setup
1. Install plugins: Git, Docker Pipeline, AWS Steps, SSH Agent
2. Add credentials:
   - `ec2-host` — EC2 public IP/hostname
   - `ec2-ssh-key` — SSH private key (Secret File)
   - `s3-bucket-name` — S3 bucket name

### Branching Strategy (Git Flow)
```
main         ← production, auto-deploys after approval gate
develop      ← staging, auto-deploys on push
feature/*    ← feature branches, PR into develop
hotfix/*     ← urgent fixes, PR into main
```

---

## 🔒 Security Best Practices

- JWT tokens stored in `localStorage` (suitable for this scope; use httpOnly cookies for higher security)
- Passwords hashed with `bcrypt` (cost factor 12)
- `.env` file never committed (in `.gitignore`)
- IAM roles follow least-privilege principle
- SSH access restricted to known IPs
- RDS not publicly accessible (VPC-only)
- Jenkins credentials stored encrypted, never in code

---

## 📊 Project Planning (Agile/Scrum)

### Sprint 1 (Week 1) — Foundation
- [x] DB schema design
- [x] FastAPI auth endpoints (register/login)
- [x] Frontend auth screens
- [x] Git repo setup, branching strategy

### Sprint 2 (Week 2) — Core Features
- [x] Task CRUD API
- [x] Timer UI with task selection
- [x] Activity logging API
- [x] Calendar view frontend

### Sprint 3 (Week 3) — DevOps
- [x] Dockerfile & docker-compose
- [x] Jenkinsfile CI/CD pipeline
- [x] GitHub Actions workflow
- [x] AWS infrastructure setup

### Sprint 4 (Week 4) — Polish & Deploy
- [ ] Load balancer + HTTPS (ACM cert)
- [ ] Auto Scaling Group
- [ ] Monitoring (CloudWatch)
- [ ] Final demo & documentation

---

## 🧪 Running Tests
```bash
cd backend
pytest tests/ -v
```

---

## 👤 Team
- Developer: [Your Name]
- Course: DevOps / Cloud Infrastructure
- Marks Target: 10/10
