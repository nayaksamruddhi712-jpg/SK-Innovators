# AI Resume Screening & Candidate Ranking System

*Team:* SK-Innovators (nayaksamruddhi712-jpg & kamalamanjula2008-hub)  
*Event:* VertechX 14.0 Hackathon

An automated, multi-agent Python system designed to parse PDF resumes, extract structured candidate profiles, filter out irrelevant experience, detect missing information, dynamically rank candidates against any job description, and generate detailed evaluation reports.

---

## Multi-Agent Architecture

The system processes resumes through a modular four-stage pipeline orchestrated by main.py:

1. *Extraction Agent (resume_parser.py):*
   - Reads raw text from PDF resumes using pypdf.
   - Extracts key fields: *Name, **Email, **Phone, **Skills, **Experience, and **Education*.
   - Explicitly flags absent details in a missing_fields list so incomplete applications are caught automatically.

2. *Skill Matching & Ranking Agent (ranking_agent.py):*
   - Compares candidate profiles against the target requirements in job_description.txt.
   - Filters out unrelated experience (such as non-technical roles) so only job-relevant skills contribute to the score.
   - Dynamically re-scores and re-ranks all candidates whenever job_description.txt is updated.

3. *Report Generation Agent (report_agent.py):*
   - Produces clean, human-readable and machine-readable evaluation summaries saved to reports/evaluation_report.md and reports/evaluation_report.json.
   - Highlights each candidate's rank, match score, matched skills, missing fields, and hiring recommendation.

4. *Test Dataset Generator (generate_sample_resumes.py):*
   - Generates 12 realistic PDF resumes inside resumes/ using fpdf2, including strong matches, partial matches, profiles with missing contact/education fields, and profiles with irrelevant experience.

---

## Project Structure

text
SK-Innovators/
├── main.py                      # End-to-end multi-agent pipeline runner
├── resume_parser.py             # PDF text extraction & missing field detection
├── ranking_agent.py             # Skill matching & dynamic candidate ranking
├── report_agent.py              # Markdown & JSON evaluation report builder
├── generate_sample_resumes.py   # Script to generate 12 test PDF resumes
├── job_description.txt          # Editable target job description
├── requirements.txt             # Python dependencies (pypdf, fpdf2)
├── resumes/                     # Folder containing sample PDF resumes
└── reports/                     # Generated evaluation reports (.md & .json)


---

## How to Run

### 1. Clone the Repository
bash
git clone https://github.com/nayaksamruddhi712-jpg/SK-Innovators.git
cd SK-Innovators


### 2. Install Dependencies
bash
pip install -r requirements.txt


### 3. Run the Screening Pipeline
bash
python main.py
'''
View the ranked candidate output directly in your terminal or open reports/evaluation_report.md for the full breakdown.

### 4. Test Dynamic Re-Ranking
1. Open job_description.txt and modify the required skills or role (e.g., switch from Backend Python Developer to Frontend React Developer).
2. Run python main.py again to see candidate scores and rankings update automatically.
