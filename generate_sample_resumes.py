"""
Sample Resume Generator
-----------------------
Generates 12 realistic PDF resumes in the `resumes/` folder for testing
the AI Resume Screening System (Software Developer role):
  - 8 strong or partial Software Developer matches
  - 2 resumes missing critical fields (email, phone, or education)
  - 2 resumes with completely irrelevant experience (Chef, Retail Cashier)
"""

from pathlib import Path
from fpdf import FPDF


RESUMES_DIR = Path(__file__).resolve().parent / "resumes"

SAMPLE_RESUMES = [
    # --- 4 Strong Software Developer Matches ---
    {
        "filename": "aarav_sharma_resume.pdf",
        "name": "Aarav Sharma",
        "contact": "Email: aarav.sharma@example.com | Phone: +91-98765-43210 | GitHub: github.com/aaravsharma | Bengaluru, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Backend Software Developer with 4 years of experience building scalable REST APIs and microservices in Python and FastAPI. Strong background in PostgreSQL, Docker, CI/CD, and AWS cloud deployments."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: Python, SQL, Bash, JavaScript",
                    "Frameworks: FastAPI, Django, Flask, Pytest",
                    "Databases & Cloud: PostgreSQL, Redis, Docker, Kubernetes, AWS (EC2, S3, RDS)",
                    "Tools: Git, GitHub Actions, Linux, Postman",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Software Developer | FinEdge Tech Solutions (2023 - Present)",
                    "- Designed and maintained 15+ FastAPI microservices handling 50k+ daily requests.",
                    "- Optimized PostgreSQL queries and added Redis caching, cutting API latency by 38%.",
                    "- Automated testing and Docker deployments via GitHub Actions CI/CD pipelines.",
                    "Junior Backend Developer | CloudPulse Labs (2021 - 2023)",
                    "- Built Django REST APIs for user authentication, billing, and webhook processing.",
                    "- Wrote unit and integration tests using pytest, achieving 88% code coverage.",
                ],
            ),
            (
                "PROJECTS",
                [
                    "Distributed Task Queue: Built an async job processor using Python, Celery, and RabbitMQ.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.Tech in Computer Science and Engineering | NIT Surat (2017 - 2021) | CGPA: 8.6/10",
                ],
            ),
        ],
    },
    {
        "filename": "priya_nair_resume.pdf",
        "name": "Priya Nair",
        "contact": "Email: priya.nair@example.com | Phone: +91-98201-55432 | LinkedIn: linkedin.com/in/priyanair | Pune, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Full-Stack Software Developer with 3.5 years of experience delivering end-to-end web applications using Python, TypeScript, React, and Node.js. Passionate about clean architecture and agile delivery."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: Python, TypeScript, JavaScript, HTML5, CSS3, SQL",
                    "Frontend & Backend: React, Next.js, Node.js, Express, Django",
                    "Databases & DevOps: MongoDB, PostgreSQL, Docker, AWS, Git",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Full-Stack Software Engineer | BrightStack Systems (2022 - Present)",
                    "- Developed customer-facing SaaS dashboards using React, TypeScript, and REST APIs.",
                    "- Implemented backend services in Python/Django and integrated Stripe payment webhooks.",
                    "- Mentored 2 interns and conducted weekly code reviews across a 6-person team.",
                    "Associate Software Developer | WebCraft India (2021 - 2022)",
                    "- Built reusable UI components and reduced frontend bundle size by 25%.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.E. in Information Technology | Pune Institute of Computer Technology (2017 - 2021)",
                ],
            ),
        ],
    },
    {
        "filename": "rohan_deshmukh_resume.pdf",
        "name": "Rohan Deshmukh",
        "contact": "Email: rohan.deshmukh@example.com | Phone: +91-97654-11223 | Mumbai, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Software Engineer with 5 years of experience in Java, Python, Spring Boot, and distributed backend systems. Experienced in high-availability architectures and automated testing."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: Java, Python, Go, SQL",
                    "Frameworks: Spring Boot, Flask, gRPC, JUnit, Pytest",
                    "Infrastructure: Docker, Kubernetes, Kafka, PostgreSQL, AWS, Terraform",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Senior Software Developer | ScaleGrid Technologies (2022 - Present)",
                    "- Architected event-driven order processing pipelines using Kafka and Spring Boot.",
                    "- Built internal Python CLI tools for log aggregation and deployment verification.",
                    "Software Developer | NexaCore Software (2019 - 2022)",
                    "- Migrated legacy monolithic modules to containerized REST services on AWS ECS.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "M.Tech in Computer Science | IIT Bombay (2017 - 2019)",
                    "B.E. in Computer Engineering | Mumbai University (2013 - 2017)",
                ],
            ),
        ],
    },
    {
        "filename": "ananya_kulkarni_resume.pdf",
        "name": "Ananya Kulkarni",
        "contact": "Email: ananya.kulkarni@example.com | Phone: +91-99112-77889 | Hyderabad, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Software Developer specializing in Python backend services and applied AI integration. Experience building NLP pipelines, RESTful APIs, and containerized ML services."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: Python, C++, SQL",
                    "Frameworks & Libraries: FastAPI, Flask, Scikit-learn, PyTorch, LangChain",
                    "Tools & Databases: PostgreSQL, FAISS, Docker, Git, Linux",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Python & AI Software Developer | IntelliFlow AI (2022 - Present)",
                    "- Built FastAPI endpoints serving document parsing and semantic search models.",
                    "- Engineered ETL scripts processing 100k+ PDF documents with pypdf and PostgreSQL.",
                    "Software Engineer Intern | DataSpark Analytics (2021 - 2022)",
                    "- Automated data validation checks and wrote unit tests in pytest.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.Tech in Computer Science | IIIT Hyderabad (2018 - 2022) | GPA: 8.9/10",
                ],
            ),
        ],
    },
    # --- 4 Partial Software Developer Matches ---
    {
        "filename": "vikram_patel_resume.pdf",
        "name": "Vikram Patel",
        "contact": "Email: vikram.patel@example.com | Phone: +91-98980-12345 | Ahmedabad, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Entry-level Junior Web Developer with 6 months of internship experience building responsive websites using HTML, CSS, JavaScript, and basic React. Eager to grow into a full-time Software Developer role."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: HTML5, CSS3, JavaScript, basic Python",
                    "Frameworks: React (beginner), Bootstrap",
                    "Tools: Git, VS Code, Figma",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Web Development Intern | PixelWave Digital (Jan 2025 - Jun 2025)",
                    "- Built landing pages and contact forms for 4 small business clients.",
                    "- Fixed CSS layout bugs and improved mobile responsiveness.",
                ],
            ),
            (
                "PROJECTS",
                [
                    "Personal Portfolio Website: Responsive static site deployed on GitHub Pages.",
                    "To-Do List App: Built a browser-based task tracker using vanilla JavaScript.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "BCA (Bachelor of Computer Applications) | Gujarat University (2022 - 2025)",
                ],
            ),
        ],
    },
    {
        "filename": "sneha_iyer_resume.pdf",
        "name": "Sneha Iyer",
        "contact": "Email: sneha.iyer@example.com | Phone: +91-98450-67890 | Chennai, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "QA Automation Engineer with 3 years of experience writing Python test suites and CI test pipelines, looking to transition into a Software Developer role."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: Python, SQL",
                    "Testing & Automation: Selenium, Playwright, Pytest, Postman, Jenkins",
                    "Version Control: Git, Jira, Linux",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "QA Automation Engineer | Verity Softwares (2022 - Present)",
                    "- Maintained 300+ automated end-to-end browser and API tests in Python and pytest.",
                    "- Integrated automated regression suites into Jenkins CI pipelines.",
                    "- Collaborated with backend engineers to reproduce bugs and verify SQL data integrity.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.E. in Electronics and Communication | Anna University (2018 - 2022)",
                ],
            ),
        ],
    },
    {
        "filename": "kabir_mehta_resume.pdf",
        "name": "Kabir Mehta",
        "contact": "Email: kabir.mehta@example.com | Phone: +91-98111-33445 | Delhi, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Data Analyst with 2.5 years of experience using Python, Pandas, and SQL for business reporting and dashboarding. Interested in pivoting toward backend software development."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Programming & Querying: Python (Pandas, NumPy), SQL",
                    "Visualization: Power BI, Tableau, Microsoft Excel",
                    "Other: Jupyter Notebooks, BigQuery",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Business Data Analyst | RetailMetrics Pvt Ltd (2023 - Present)",
                    "- Wrote Python scripts to clean weekly sales CSV exports and load them into BigQuery.",
                    "- Built executive KPI dashboards in Power BI for regional sales teams.",
                    "Junior Analyst | InsightHub (2022 - 2023)",
                    "- Automated weekly Excel reports using SQL queries and Python scripts.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.Sc. in Statistics | Delhi University (2019 - 2022)",
                ],
            ),
        ],
    },
    {
        "filename": "meera_joshi_resume.pdf",
        "name": "Meera Joshi",
        "contact": "Email: meera.joshi@example.com | Phone: +91-97300-88990 | Nagpur, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Frontend UI Developer with 2 years of experience crafting accessible user interfaces in React and Tailwind CSS. Limited exposure to backend APIs, databases, and server-side programming."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Frontend: HTML5, CSS3, JavaScript (ES6+), React, Tailwind CSS",
                    "Design & Tools: Figma, Adobe XD, Git",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Frontend Developer | CreativeUI Studio (2023 - Present)",
                    "- Converted Figma wireframes into responsive React components.",
                    "- Worked closely with UX designers to improve accessibility (WCAG) compliance.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.Tech in Information Technology | Nagpur University (2019 - 2023)",
                ],
            ),
        ],
    },
    # --- 2 Resumes Missing Critical Fields (Email, Phone, or Education) ---
    {
        "filename": "arjun_verma_resume.pdf",
        "name": "Arjun Verma",
        # Intentionally missing BOTH email and phone number
        "contact": "Location: Bengaluru, India | GitHub: github.com/arjunverma",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Software Developer with 3 years of experience building Python and Node.js backend services, RESTful APIs, and PostgreSQL databases."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: Python, JavaScript, SQL",
                    "Frameworks: Django, FastAPI, Express.js",
                    "Tools: Docker, Git, PostgreSQL, AWS",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Software Engineer | Nimbus Cloud Apps (2022 - Present)",
                    "- Built multi-tenant REST APIs in FastAPI and managed PostgreSQL schema migrations.",
                    "- Reduced container build times by 40% using multi-stage Dockerfiles.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.Tech in Computer Science | VIT Vellore (2018 - 2022)",
                ],
            ),
        ],
    },
    {
        "filename": "neha_kapoor_resume.pdf",
        "name": "Neha Kapoor",
        # Intentionally missing phone number (and Education section is omitted below)
        "contact": "Email: neha.kapoor@example.com | Noida, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Software Developer with 2.5 years of experience in Python, Flask, and React web development."
                ],
            ),
            (
                "TECHNICAL SKILLS",
                [
                    "Languages: Python, JavaScript, SQL",
                    "Frameworks: Flask, React, SQLAlchemy",
                    "Tools: Git, Docker, MySQL",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Software Developer | OrbitTech Labs (2023 - Present)",
                    "- Developed internal inventory REST APIs using Flask and MySQL.",
                    "- Created interactive React admin tables with server-side pagination.",
                ],
            ),
            # Intentionally missing EDUCATION section
        ],
    },
    # --- 2 Resumes with Completely Irrelevant Experience ---
    {
        "filename": "ramesh_gupta_resume.pdf",
        "name": "Ramesh Gupta",
        "contact": "Email: ramesh.gupta@example.com | Phone: +91-98222-44556 | Jaipur, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Executive Head Chef with 9 years of culinary leadership in five-star hotels and fine-dining restaurants. Skilled in menu engineering, kitchen staff management, food cost control, and HACCP hygiene compliance."
                ],
            ),
            (
                "CORE COMPETENCIES",
                [
                    "Culinary Operations: North Indian, Continental, Tandoor, Banquets",
                    "Kitchen Management: Menu Planning, Vendor Procurement, Food Safety (FSSAI/HACCP)",
                    "Leadership: Brigades of 25+ cooks, Shift Scheduling, Inventory Audits",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Executive Chef | Royal Heritage Resort, Jaipur (2021 - Present)",
                    "- Managed daily kitchen operations for a 180-seat restaurant and banquet hall.",
                    "- Designed seasonal tasting menus and reduced raw ingredient spoilage by 18%.",
                    "Sous Chef | Grand Palace Hotel (2017 - 2021)",
                    "- Supervised prep stations, trained junior line cooks, and maintained food quality standards.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "Diploma in Culinary Arts and Hotel Management | IHM Jaipur (2014 - 2017)",
                ],
            ),
        ],
    },
    {
        "filename": "pooja_singh_resume.pdf",
        "name": "Pooja Singh",
        "contact": "Email: pooja.singh@example.com | Phone: +91-98333-99001 | Lucknow, India",
        "sections": [
            (
                "PROFESSIONAL SUMMARY",
                [
                    "Dependable Retail Cashier and Store Associate with 4 years of experience handling high-volume checkout counters, cash drawer reconciliation, customer inquiries, and store merchandising."
                ],
            ),
            (
                "KEY SKILLS",
                [
                    "Point of Sale (POS) Billing & Cash Handling",
                    "Card/UPI Payment Processing & End-of-Day Register Balancing",
                    "Customer Service, Shelf Restocking, Barcode Price Tagging",
                ],
            ),
            (
                "EXPERIENCE",
                [
                    "Senior Retail Cashier | MetroMart Superstore (2023 - Present)",
                    "- Processed 200+ daily customer checkouts accurately with zero cash discrepancies.",
                    "- Assisted customers with returns, loyalty card sign-ups, and product location.",
                    "Store Associate | ValueBazaar Mart (2021 - 2023)",
                    "- Organized promotional aisle displays and replenished low-stock shelves.",
                ],
            ),
            (
                "EDUCATION",
                [
                    "B.Com (Bachelor of Commerce) | Lucknow University (2018 - 2021)",
                ],
            ),
        ],
    },
]


def create_resume_pdf(resume_data: dict, output_path: Path) -> None:
    """Create a clean, readable single-column PDF resume using FPDF."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Candidate Name Header
    pdf.set_font("Helvetica", style="B", size=18)
    pdf.cell(0, 10, resume_data["name"], new_x="LMARGIN", new_y="NEXT")

    # Contact Info Line
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, resume_data["contact"])
    pdf.ln(4)

    # Resume Sections
    for section_title, lines in resume_data["sections"]:
        pdf.set_font("Helvetica", style="B", size=12)
        pdf.cell(0, 8, section_title, new_x="LMARGIN", new_y="NEXT")

        # Thin divider line under each section heading
        y = pdf.get_y()
        pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
        pdf.ln(2)

        pdf.set_font("Helvetica", size=10)
        for line in lines:
            pdf.multi_cell(0, 5.5, line)
            pdf.ln(1)
        pdf.ln(2)

    pdf.output(str(output_path))


def main() -> None:
    RESUMES_DIR.mkdir(parents=True, exist_ok=True)
    for resume in SAMPLE_RESUMES:
        output_file = RESUMES_DIR / resume["filename"]
        create_resume_pdf(resume, output_file)
        print(f"Generated: {output_file.name}")

    print(f"\nDone! Created {len(SAMPLE_RESUMES)} sample PDFs in '{RESUMES_DIR}'.")


if __name__ == "__main__":
    main()
