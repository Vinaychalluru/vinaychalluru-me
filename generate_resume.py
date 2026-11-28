from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.colors import HexColor

def generate_resume(output_path):
    doc = SimpleDocTemplate(output_path, pagesize=letter,
                            rightMargin=50, leftMargin=50,
                            topMargin=50, bottomMargin=50)

    styles = getSampleStyleSheet()

    # Define custom styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=HexColor("#333333"),
        alignment=TA_CENTER,
        spaceAfter=10
    )

    subtitle_style = ParagraphStyle(
        'SubtitleStyle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=HexColor("#666666"),
        alignment=TA_CENTER,
        spaceAfter=15
    )

    header_info_style = ParagraphStyle(
        'HeaderInfo',
        parent=styles['Normal'],
        fontSize=10,
        alignment=TA_CENTER,
        spaceAfter=2
    )

    section_header_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=HexColor("#369188"),
        spaceBefore=12,
        spaceAfter=4,
        textTransform='uppercase'
    )

    job_title_style = ParagraphStyle(
        'JobTitle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=HexColor("#000000"),
        spaceBefore=4
    )

    company_style = ParagraphStyle(
        'Company',
        parent=styles['Normal'],
        fontSize=10.5,
        textColor=HexColor("#444444"),
        italic=True,
        spaceAfter=5
    )

    normal_style = styles['Normal']
    normal_style.fontSize = 9.5
    normal_style.leading = 11.5

    content = []

    # Header
    content.append(Paragraph("Vinay Kumar Challuru", title_style))
    content.append(Paragraph("Associate Director | AI Engineer &amp; Solution Architect | Python &middot; Cloud &middot; GenAI", subtitle_style))

    # Clickable links in header
    contact_info = (
        "Mobile: <a href='tel:+919790369066'>+91-9790369066</a> | "
        "Email: <a href='mailto:challuru.vinay@gmail.com'>challuru.vinay@gmail.com</a><br/>"
        "LinkedIn: <a href='https://www.linkedin.com/in/vinaychalluru/'>linkedin.com/in/vinaychalluru</a> | "
        "GitHub: <a href='https://github.com/Vinaychalluru'>github.com/Vinaychalluru</a><br/>"
        "Website: <a href='https://vinaychalluru.azurewebsites.net/'>vinaychalluru.azurewebsites.net</a>"
    )
    content.append(Paragraph(contact_info, header_info_style))
    content.append(Spacer(1, 15))

    # Professional Summary
    content.append(Paragraph("Professional Summary", section_header_style))
    summary_text = (
        "Associate Director at Illumina with 14+ years as a solution architect and AI engineer, designing cloud-native platforms on Azure, AWS, and GCP. "
        "Practises generative AI engineering as a core discipline — building agent-based tooling with Claude SDK, Claude Code CLI, Gemini, "
        "and Google AI Studio; designing multi-agent orchestration, fan-out patterns, and RAG pipelines; and applying prompt engineering "
        "techniques (chain-of-thought, few-shot, system prompting) in production. Currently expanding into Azure AI Foundry for enterprise "
        "generative AI deployment. Brings a track record of reducing cloud infrastructure costs through deliberate architecture and right-sizing decisions. "
        "10+ years leading and mentoring engineering teams of 15+, including reskilling 30–40 engineers from .NET to Python. "
        "Active in the AI practitioner community through conference and meetup participation."
    )
    content.append(Paragraph(summary_text, normal_style))

    # Skills & Expertise
    content.append(Paragraph("Skills & Expertise", section_header_style))
    skills = [
        "<b>AI &amp; Agentic Systems:</b> Claude SDK, Claude Code CLI, Gemini, Google AI Studio, Azure AI Foundry, MCP (Model Context Protocol) integrations, SKILL.md-based capability frameworks, prompt engineering (chain-of-thought, few-shot, system prompting), multi-agent orchestration, fan-out patterns, RAG pipeline design, semantic search, responsible AI guardrails",
        "<b>Backend & API:</b> Python (Django, FastAPI), RESTful web services, microservices architecture, relational databases (MySQL, SQL Server)",
        "<b>Infrastructure:</b> Microsoft Azure, AWS &amp; GCP, serverless architectures, containerisation (Docker), Linux &amp; shell scripting",
        "<b>Engineering Quality:</b> Code profiling, performance optimisation, load testing, gap analysis",
        "<b>Leadership:</b> Agile / Scrum, team leadership, stakeholder management, technical mentorship"
    ]
    for skill in skills:
        content.append(Paragraph(f"&bull; {skill}", normal_style))
        content.append(Spacer(1, 1))

    # Work Experience
    content.append(Paragraph("Work Experience", section_header_style))

    experiences = [
        {
            "title": "Associate Director",
            "company": "Illumina — Bengaluru, India (Nov 2026 – Present)",
            "bullets": [
                "Leading engineering and architecture initiatives, bringing cloud-native and AI engineering practice to enterprise-scale platforms.",
            ]
        },
        {
            "title": "Solution Architect",
            "company": "GyanSys — Chennai, India (Jul 2023 – Nov 2026)",
            "bullets": [
                "Mentored and reskilled 30–40 engineers transitioning from .NET to Python, establishing internal training materials and code review standards for the migration.",
                "Improved core computation logic performance by 70% using code profiling tools — recognised with a client commendation and the Delivery Excellence Award.",
                "Delivered three concurrent Python projects on Azure and AWS while running production support for two live applications.",
                "Architected, deployed, and managed four Azure Functions exposing 20+ endpoints, including a SQL Server-backed service serving 200,000+ requests a month.",
                "Replaced static PDF reports with self-serve Google Looker Studio dashboards, and built Azure alerting and monitoring for production visibility.",
                "Helped reduce cloud infrastructure costs by right-sizing architecture and resources across Azure and AWS workloads.",
            ]
        },
        {
            "title": "Python Lead Developer",
            "company": "Solaris Softlabs — Chennai, India (Sep 2022 – Jun 2023)",
            "bullets": [
                "Built Python REST API backends for proprietary hospitality platforms, owning authentication, business logic, and database integration.",
                "Introduced structured code review processes and Python best practices within a team of 5+ engineers, reducing post-release defects.",
                "Partnered with stakeholders to right-size Azure resources, reducing infrastructure overhead while meeting SLA targets."
            ]
        },
        {
            "title": "Senior Technical Lead",
            "company": "Kimeka — Chennai, India (Oct 2021 – Aug 2022)",
            "bullets": [
                "Collaborated with clients to translate business requirements into scalable technical architectures.",
                "Ran performance profiling workshops for the engineering team and introduced benchmarking standards across critical services.",
                "Served as the primary technical liaison for client communication."
            ]
        },
        {
            "title": "Technical Lead",
            "company": "Future Focus Infotech — Chennai, India (Aug 2019 – Oct 2021)",
            "bullets": [
                "Facilitated Agile/Scrum ceremonies and enforced development best practices.",
                "Modernised legacy systems through automated validation frameworks and code quality refactoring.",
                "Built process-automation workflows in Azure Logic Apps, along with SQL-based data extraction pipelines.",
                "Authored Python automation scripts using pandas to extract, cleanse, and consolidate data, generating formatted Excel reports for business users."
            ]
        },
        {
            "title": "Programmer Analyst to Senior Associate",
            "company": "Cognizant — Chennai, India &amp; Bentonville, AR (Nov 2012 – Aug 2019)",
            "bullets": [
                "Built production-grade automation and optimised algorithmic performance for business-critical systems.",
                "Led development of production-ready automation scripts and modernised legacy data-migration frameworks.",
                "Collaborated directly with business users in the US (Bentonville, AR) to resolve mission-critical production issues.",
                "Automated recurring manual activities using Bash scripting, significantly reducing operational overhead."
            ]
        }
    ]

    for exp in experiences:
        content.append(Paragraph(f"<b>{exp['title']}</b>", job_title_style))
        content.append(Paragraph(exp["company"], company_style))
        for bullet in exp["bullets"]:
            content.append(Paragraph(f"&bull; {bullet}", normal_style))
        content.append(Spacer(1, 4))

    # Education
    content.append(Paragraph("Education", section_header_style))
    content.append(Paragraph("<b>M.S. in Software Engineering</b> — VIT University, Vellore, India", normal_style))

    # Key Achievements
    content.append(Paragraph("Key Achievements", section_header_style))
    achievements = [
        "Boosted day-to-day development productivity by <b>~50%</b> through systematic use of Claude, accelerating delivery across concurrent projects.",
        "Improved a client's core computation logic performance by <b>70%</b> through code profiling.",
        "Implemented robust serverless solutions using <b>Azure Functions</b> for critical business workflows.",
        "Developed automated shell scripts recognised in the Cognizant Innovation Portfolio.",
        "Recipient of multiple awards, including the <b>Delivery Excellence</b> and <b>Accountability</b> Awards."
    ]
    for ach in achievements:
        content.append(Paragraph(f"&bull; {ach}", normal_style))

    # Build PDF
    doc.build(content)

if __name__ == "__main__":
    generate_resume("app/staticfiles/about/files/Vinay_AD_AI_Architect.pdf")
    print("Resume generated successfully.")
