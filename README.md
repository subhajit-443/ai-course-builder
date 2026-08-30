# 🎓 AI Course Creator & Studio

An end-to-end, production-grade EdTech platform for building, editing, refining, and exporting comprehensive educational courses. Features a modern Single-Page Application (SPA) frontend, FastAPI backend, PostgreSQL persistence, Gmail-restricted authentication, Google OAuth sign-in, and a 15,000+ character textbook-quality AI lesson content engine.

---

## 📋 Table of Contents

- [🌟 Key Features](#-key-features)
- [🛠️ Tech Stack & Architecture](#️-tech-stack--architecture)
- [📁 Repository Structure](#-repository-structure)
- [🗄️ Database Setup (PostgreSQL / SQLite)](#️-database-setup-postgresql--sqlite)
- [🚀 Quickstart & Installation](#-quickstart--installation)
- [🧪 User Workflow Guide](#-user-workflow-guide)
- [🔒 Authentication & Security](#-authentication--security)

---

## 🌟 Key Features

1. **🔐 Gmail-Restricted Authentication & Google Sign-In**:
   - Enforces strict `@gmail.com` email validation on signup, login, and OAuth.
   - Includes official **Sign in with Google** button integrated with Google Identity Services SDK (`POST /api/auth/google-login`).

2. **🪄 Course Wizard (Bloom's Taxonomy)**:
   - Auto-generates structured syllabi grounded in Bloom's Taxonomy cognitive verbs (`Remember`, `Understand`, `Apply`, `Analyze`, `Evaluate`, `Create`).
   - Dynamic per-topic module and lesson title generation.

3. **🎨 Studio Editor & 15,000+ Character AI Lesson Engine**:
   - Live side-by-side Markdown editor with split real-time rendering.
   - One-click AI lesson generation producing **textbook-quality documentation (~15,000+ characters / ~1,500 words per lesson)** including:
     - 🎯 Executive Overview & Prerequisites
     - 💡 Deep-Dive Theoretical Framework & Industry Background
     - 🏗️ ASCII System Architecture Flowcharts & Data Topologies
     - 💻 Production-Grade Typed Code Implementations (`dataclasses`, logging, error boundaries)
     - 🧪 Automated Unit Test Suites (`unittest`)
     - ⚠️ Comparative Trade-off & Security Matrices
     - 📌 Self-Assessment Challenges & Practice Exercises
   - Inline AI Refinement Engine with quick action pills (*Simplify Tone*, *Add Code Examples*, *Expand Details*) and custom prompt instructions.

4. **📝 Interactive Knowledge Checks**:
   - Module-level dynamic multiple-choice quiz generator with instant stateful feedback, score metrics, and pedagogical explanations.

5. **📥 Export & Share**:
   - Compiles the full course (metadata, syllabus, lesson content, and quizzes) into a single downloadable `.md` Markdown file.

6. **🎨 Cyber Mint Emerald & Solar Amber Gold Theme**:
   - High-contrast obsidian visual interface (`#050c14`) styled with vibrant Cyber Mint Emerald (`#00f5a0`) and Solar Gold (`#ffb703`) design tokens.

---

## 🛠️ Tech Stack & Architecture

- **Backend Framework:** [FastAPI](https://fastapi.tiangolo.com/) (Python REST API)
- **Database & ORM:** [SQLModel](https://sqlmodel.tiangolo.com/) (SQLAlchemy + Pydantic) supporting **PostgreSQL** & **SQLite**
- **Database Driver:** `psycopg2-binary` with production connection pooling (`pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`)
- **Security:** `passlib[bcrypt]` password hashing & `python-jose` JWT authentication
- **AI Integration:** OpenAI API (`gpt-4o-mini`) + built-in smart local fallback engine
- **Frontend Framework:** Vanilla HTML5, CSS3 (Modern Glassmorphism & Cyber Mint design), ES6 JavaScript SPA

---

## 📁 Repository Structure

```
ai-course-builder/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI server, static file mounting & lifespan startup
│   │   ├── config.py        # Settings & environment configuration
│   │   ├── database.py      # PostgreSQL / SQLite connection pooling engine
│   │   ├── models.py        # SQLModel table definitions (User, Course, Module, Lesson, Quiz)
│   │   ├── schemas.py       # Pydantic request/response DTOs & Google OAuth schemas
│   │   ├── security.py      # Password hashing & JWT token handling
│   │   ├── services/
   │   │   └── llm.py       # Textbook-quality lesson content & quiz LLM engine
│   │   └── routers/
│   │       ├── auth.py      # Gmail signup, login, and Google OAuth endpoints
│   │       ├── courses.py   # Course outline generation & Markdown export
│   │       ├── lessons.py   # Lesson content generation & inline refinement
│   │       └── quizzes.py   # Module quiz generation
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html           # Single Page Application HTML layout & Google Auth modal
│   ├── styles.css           # Cyber Mint Emerald & Solar Amber CSS theme system
│   └── app.js               # SPA state manager, API client & live Markdown renderer
└── README.md
```

---

## 🗄️ Database Setup (PostgreSQL / SQLite)

### Option 1: PostgreSQL Setup (Recommended)
1. Open PostgreSQL (`psql` or `pgAdmin`) and create a database named `edustudio`:
   ```sql
   CREATE DATABASE edustudio;
   ```
2. Update `DATABASE_URL` in `backend/.env`:
   ```env
   DATABASE_URL=postgresql+psycopg2://postgres:your_password@localhost:5432/edustudio
   ```

### Option 2: SQLite Local Fallback
If PostgreSQL is not installed, set `DATABASE_URL` in `backend/.env` to:
```env
DATABASE_URL=sqlite:///./ai_course_builder.db
```

---

## 🚀 Quickstart & Installation

### Prerequisites
- Python 3.9+ installed on your system.

### 1. Set Up & Launch Server

1. Open terminal and navigate to the backend directory:
   ```bash
   cd ai-course-builder/backend
   ```

2. Create a virtual environment & install dependencies:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate

   pip install -r requirements.txt
   ```

3. Configure environment variables:
   Create or edit `backend/.env`:
   ```env
   JWT_SECRET=super_secret_jwt_key_change_in_production_123456789
   DATABASE_URL=postgresql+psycopg2://postgres:your_password@localhost:5432/edustudio
   OPENAI_API_KEY=sk-your-openai-key-here
   ```

4. Launch the application server:
   ```bash
   python -m uvicorn app.main:app --port 8000
   ```

5. Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your web browser!

---

## 🧪 User Workflow Guide

1. **Sign Up / Sign In**:
   - Navigate to `http://127.0.0.1:8000` and click **Sign In**.
   - Sign up with any `@gmail.com` address or click **Sign in with Google (@gmail.com)**.
2. **Course Wizard**:
   - Enter your topic (e.g., *Cloud Native Architecture & Microservices*), select target level, target audience, and module/lesson counts.
   - Click **Generate Course Syllabus** to create a Bloom's Taxonomy syllabus tree.
3. **Studio Editor**:
   - Select your course and navigate the lesson tree on the left sidebar.
   - Click **⚡ Generate AI Content** to generate a 15,000-character textbook-quality lesson.
   - Use the **Inline AI Refinement Engine** (*Simplify Tone*, *Add Code Examples*, *Expand Details*) to polish your text.
4. **Knowledge Checks**:
   - Click **🎲 Generate Module Quiz** to attempt module-level multiple choice questions with instant score feedback and pedagogical explanations.
5. **Export & Share**:
   - View compiled course Markdown and click **⬇️ Download Markdown (.md)** to export.

---

## 🔒 Authentication & Security

- **Domain Restriction:** Only `@gmail.com` email addresses are permitted. Non-gmail emails return `400 Bad Request`.
- **JWT Protection:** Authorization Bearer tokens guard all course creation, editing, and quiz routes.
- **Password Hashing:** Passwords hashed with `bcrypt`.
