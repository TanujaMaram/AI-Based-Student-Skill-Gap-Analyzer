# 🎓 AI Student Skill Gap Analyzer

A beginner-friendly, interactive web application built with **Python, Streamlit, Pandas, Scikit-learn, and Matplotlib** that compares a student's current technical skills against industry requirements for top tech careers, computes a **Skill Match & Career Readiness Score**, recommends **free learning resources** for every missing skill, and exports a **Downloadable PDF Report**.

---

## ✨ Features

1. **Student Profile & Quick-Start Samples**
   - Enter Name, College, Degree, Department, and Technical Skills (via searchable multi-select or comma-separated text with smart alias detection like `js`, `py`, `sklearn`, `dsa`).
   - Includes 1-click sample student profiles so beginners can explore the dashboard immediately.
2. **6 Tech Career Paths**
   - `Python Developer`
   - `Java Developer`
   - `Data Analyst`
   - `Web Developer`
   - `Full Stack Developer`
   - `Machine Learning Engineer`
3. **AI-Powered Skill Gap Analysis (Pandas + Scikit-learn)**
   - Calculates exact **Skill Match Score (%)**, weighted demand coverage, and **Scikit-learn TF-IDF Cosine Similarity** to produce an overall **Career Readiness Score**.
   - Benchmarks your current skills across **all 6 careers** simultaneously.
4. **Interactive Blue & White Dashboard (Matplotlib + Streamlit)**
   - Skill Match & Readiness Donut Chart
   - Category Coverage Stacked Bar Chart
   - Top Missing Skills by Industry Priority Chart
   - Cross-Career Fit Comparison Chart
5. **Personalized Learning Roadmap**
   - Curated **100% free** learning resources (MDN, Kaggle Learn, Python.org, MOOC.fi, freeCodeCamp, Scikit-learn Docs, etc.) for every missing skill, grouped by roadmap phase and estimated study hours.
6. **AI Resume Analyzer (PyMuPDF)**
   - Upload any text-based **PDF resume** directly in the sidebar.
   - Automatically extracts technical skills (`Python`, `Java`, `SQL`, `HTML`, `CSS`, `JavaScript`, `React`, `Machine Learning`, `Data Science`, `Excel`, `Power BI`, etc.), **Education**, and **Experience / Projects**.
   - Auto-populates your profile, updates matched/missing skills and skill match percentage, generates personalized learning recommendations, and includes Resume Insights in the downloadable PDF report.
   - Gracefully detects and warns on scanned/image-only, encrypted, or invalid PDFs.
7. **PDF & CSV Export**
   - Download a professionally formatted **PDF Career Readiness Report** (including embedded charts, profile info, resume insights, matched/missing skills, and learning links) or export your roadmap as CSV.

---

## 📁 Project Structure

```text
Student-Skill-Gap-Analyzer/
├── app.py                        # Main Streamlit dashboard application
├── requirements.txt              # Free Python libraries
├── README.md                     # Setup & usage instructions
├── .streamlit/
│   └── config.toml               # Light blue & white Streamlit theme
├── data/
│   ├── career_skills.csv         # Sample industry job skills dataset
│   └── learning_resources.csv    # Free learning resources for every skill
├── src/
│   ├── __init__.py
│   ├── data_loader.py            # Dataset loaders, validation & skill alias normalization
│   ├── analyzer.py               # Pandas & Scikit-learn skill gap & similarity engine
│   ├── resume_analyzer.py        # PyMuPDF PDF text, skill, education & experience extractor
│   ├── charts.py                 # Blue & white Matplotlib visualizations
│   ├── pdf_report.py             # fpdf2 PDF report generator with embedded charts
│   └── styles.py                 # Custom CSS cards, badges, and responsive styling
└── tests/
    └── test_analyzer.py          # Automated pytest unit & integration tests
```

---

## 🚀 How to Run the Application (Step-by-Step for Beginners)

### 1. Open a Terminal in the Project Folder
Navigate to `Student-Skill-Gap-Analyzer`:
```powershell
cd Student-Skill-Gap-Analyzer
```

### 2. Activate the Virtual Environment (or Create One)
If `.venv` is already created in this folder, activate it:

**Windows PowerShell:**
```powershell
.\.venv\Scripts\Activate.ps1
```

If you are setting it up fresh on another machine:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Run the Streamlit App
```powershell
streamlit run app.py
```
Your default browser will automatically open `http://localhost:8501`.

### 4. Run Automated Tests (Optional)
```powershell
pytest
```
