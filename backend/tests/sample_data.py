"""Fictional sample data shared by the tests (no real people)."""
from app.services.resume_parser import analyze_resume

RESUME_TEXT = """Priya Sharma
priya.sharma@example.com | +91 98765 43210
Summary
Final-year B.Tech CSE student interested in backend development.
Education
B.Tech Computer Science and Engineering, Example Institute of Technology, 2022-2026, CGPA 8.4
Skills
Python, Java, JavaScript, MySQL, Flask, HTML, CSS, Git, GitHub, Data Structures, OOP, teamwork, communication
Projects
Library Management System
• Built a Flask web app with MySQL for book lending and member management
• Responsible for designing the database schema
Student Attendance Tracker
• Developed REST APIs using Flask and tested them with Postman
Experience
Python Intern, Sample Tech Pvt Ltd (Jun 2025 - Aug 2025)
• Worked on automating report generation using Python scripts, reducing manual effort by 40%
Certifications
Python for Everybody - Coursera
"""

UNRELATED_RESUME_TEXT = """Rahul Verma
rahul.verma@example.com
Experience
Head chef at a restaurant. Prepared menus, managed the kitchen and trained junior cooks.
Skills
Cooking, baking, inventory management
"""

JD_TEXT = """We are hiring a Python Developer.
Requirements:
- Strong Python and Flask experience
- Must know SQL and PostgreSQL, REST APIs, Git
- Experience with Docker and AWS is a plus
- Good communication and teamwork skills
Nice to have: React, machine learning basics"""


def analysis_for(text):
    """The dict that score_resume() expects, built from resume text."""
    info = analyze_resume(text)
    return {"sections": info["sections"], "email": info["email"], "skills": info["skills"],
            "format_checks": info["format_checks"], "projects": info["projects"]}
