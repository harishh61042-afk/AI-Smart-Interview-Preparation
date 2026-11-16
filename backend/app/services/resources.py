"""Curated catalogue of learning resources.

Every URL below is an official documentation site or an established learning platform.
The links were curated by hand and are NOT checked automatically at run time - if a link
ever moves, edit it here. Unknown topics return (None, None); the app never invents a URL.
"""

RESOURCES = {
    "Python": ("Python official tutorial", "https://docs.python.org/3/tutorial/"),
    "OOP": ("Python tutorial: Classes", "https://docs.python.org/3/tutorial/classes.html"),
    "Java": ("Dev.java - Learn Java", "https://dev.java/learn/"),
    "JavaScript": ("MDN JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"),
    "TypeScript": ("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html"),
    "C++": ("cppreference.com", "https://en.cppreference.com/w/"),
    "C#": ("Microsoft C# documentation", "https://learn.microsoft.com/en-us/dotnet/csharp/"),
    "Go": ("A Tour of Go", "https://go.dev/tour/"),
    "Bash": ("GNU Bash manual", "https://www.gnu.org/software/bash/manual/bash.html"),
    "HTML": ("MDN HTML reference", "https://developer.mozilla.org/en-US/docs/Web/HTML"),
    "CSS": ("MDN CSS reference", "https://developer.mozilla.org/en-US/docs/Web/CSS"),
    "Bootstrap": ("Bootstrap 5 documentation", "https://getbootstrap.com/docs/5.3/getting-started/introduction/"),
    "React": ("React - Learn", "https://react.dev/learn"),
    "Angular": ("Angular documentation", "https://angular.dev/overview"),
    "Vue.js": ("Vue.js guide", "https://vuejs.org/guide/introduction.html"),
    "Node.js": ("Node.js - Learn", "https://nodejs.org/en/learn/getting-started/introduction-to-nodejs"),
    "Express": ("Express.js guide", "https://expressjs.com/en/starter/installing.html"),
    "Flask": ("Flask tutorial", "https://flask.palletsprojects.com/en/stable/tutorial/"),
    "Django": ("Django tutorial", "https://docs.djangoproject.com/en/stable/intro/tutorial01/"),
    "FastAPI": ("FastAPI tutorial", "https://fastapi.tiangolo.com/tutorial/"),
    "Spring Boot": ("Spring: Getting started with Spring Boot", "https://spring.io/guides/gs/spring-boot"),
    "REST API": ("MDN: HTTP request methods", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods"),
    "SQL": ("SQLBolt interactive SQL lessons", "https://sqlbolt.com/"),
    "MySQL": ("MySQL tutorial (official)", "https://dev.mysql.com/doc/refman/8.0/en/tutorial.html"),
    "PostgreSQL": ("PostgreSQL tutorial (official)", "https://www.postgresql.org/docs/current/tutorial.html"),
    "MongoDB": ("MongoDB getting started", "https://www.mongodb.com/docs/manual/tutorial/getting-started/"),
    "SQLite": ("SQLite documentation", "https://www.sqlite.org/docs.html"),
    "Redis": ("Redis getting started", "https://redis.io/docs/latest/get-started/"),
    "Git": ("Pro Git book", "https://git-scm.com/book/en/v2"),
    "GitHub": ("GitHub Docs: Get started", "https://docs.github.com/en/get-started"),
    "Linux": ("Linux Journey", "https://linuxjourney.com/"),
    "Postman": ("Postman Learning Center", "https://learning.postman.com/docs/getting-started/overview/"),
    "Unit Testing": ("pytest getting started", "https://docs.pytest.org/en/stable/getting-started.html"),
    "Data Structures": ("GeeksforGeeks: Data Structures", "https://www.geeksforgeeks.org/data-structures/"),
    "AWS": ("AWS: Getting started", "https://aws.amazon.com/getting-started/"),
    "Azure": ("Microsoft Learn: Azure training", "https://learn.microsoft.com/en-us/training/azure/"),
    "Google Cloud": ("Google Cloud training", "https://cloud.google.com/learn/training"),
    "Docker": ("Docker: Get started", "https://docs.docker.com/get-started/"),
    "Kubernetes": ("Kubernetes tutorials", "https://kubernetes.io/docs/tutorials/"),
    "CI/CD": ("GitHub Actions documentation", "https://docs.github.com/en/actions"),
    "Terraform": ("HashiCorp Terraform tutorials", "https://developer.hashicorp.com/terraform/tutorials"),
    "Machine Learning": ("Google Machine Learning Crash Course", "https://developers.google.com/machine-learning/crash-course"),
    "Deep Learning": ("PyTorch tutorials", "https://pytorch.org/tutorials/"),
    "NLP": ("NLTK Book - Natural Language Processing with Python", "https://www.nltk.org/book/"),
    "scikit-learn": ("scikit-learn user guide", "https://scikit-learn.org/stable/user_guide.html"),
    "TensorFlow": ("TensorFlow tutorials", "https://www.tensorflow.org/tutorials"),
    "PyTorch": ("PyTorch tutorials", "https://pytorch.org/tutorials/"),
    "Pandas": ("pandas: Getting started", "https://pandas.pydata.org/docs/getting_started/index.html"),
    "NumPy": ("NumPy: Learn", "https://numpy.org/learn/"),
    "Data Analysis": ("pandas: Getting started", "https://pandas.pydata.org/docs/getting_started/index.html"),
    "Data Visualization": ("Matplotlib tutorials", "https://matplotlib.org/stable/tutorials/index.html"),
    "Power BI": ("Microsoft Learn: Power BI", "https://learn.microsoft.com/en-us/power-bi/fundamentals/"),
    "Tableau": ("Tableau training", "https://www.tableau.com/learn/training"),
    "Excel": ("Microsoft Excel help & learning", "https://support.microsoft.com/en-us/excel"),
    "Generative AI": ("Google Gemini API docs", "https://ai.google.dev/gemini-api/docs"),
    "Problem Solving": ("LeetCode practice problems", "https://leetcode.com/problemset/"),
    "Security": ("OWASP Top Ten", "https://owasp.org/www-project-top-ten/"),
    # interview practice
    "Interview": ("GeeksforGeeks interview preparation", "https://www.geeksforgeeks.org/interview-corner/"),
    "Coding practice": ("HackerRank", "https://www.hackerrank.com/"),
}

# Certification AREAS (official provider pages). Always check current availability and cost.
CERTIFICATIONS = {
    "AWS": ("AWS Certified Cloud Practitioner", "https://aws.amazon.com/certification/certified-cloud-practitioner/"),
    "Azure": ("Microsoft Azure Fundamentals (AZ-900)", "https://learn.microsoft.com/en-us/credentials/certifications/azure-fundamentals/"),
    "Google Cloud": ("Google Cloud Digital Leader", "https://cloud.google.com/learn/certification/cloud-digital-leader"),
    "Kubernetes": ("Certified Kubernetes Application Developer (CKAD)",
                   "https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/"),
    "Power BI": ("Microsoft Power BI Data Analyst (PL-300)", "https://learn.microsoft.com/en-us/credentials/certifications/data-analyst-associate/"),
}

PROJECT_IDEAS = {
    "python developer": "Build a Flask REST API with user login and a MySQL database, then write pytest tests for it",
    "full stack developer": "Build a task-manager web app with a JavaScript front end, a REST API and a SQL database",
    "frontend developer": "Build a responsive portfolio and a small dashboard that fetches data from a public API",
    "backend developer": "Build a REST API with authentication, pagination and a database, and containerise it with Docker",
    "java developer": "Build a student-records REST API with Spring Boot and a relational database",
    "data analyst": "Analyse a public dataset with SQL and pandas and publish a dashboard with 5 insights",
    "data scientist": "Train and compare three models on a public dataset and write up the evaluation metrics",
    "machine learning engineer": "Train a model, wrap it in an API and containerise the service",
    "devops engineer": "Containerise an app and add a CI pipeline that tests and builds it automatically",
    "software engineer": "Build a command-line project with unit tests and solve 30 data-structure problems",
    "web developer": "Build a multi-page website with a contact form backed by a small server",
}


def get_resource(topic):
    """Return (title, url) for a skill/topic or (None, None) when it is not in the catalogue."""
    return RESOURCES.get(topic, (None, None))


def get_certification(skill):
    return CERTIFICATIONS.get(skill)


def project_idea_for_role(role):
    role = (role or "").lower()
    for key, idea in PROJECT_IDEAS.items():
        if key in role or (len(role) > 3 and role in key):
            return idea
    return "Build an end-to-end project for your target role, host it on GitHub with a clear README and tests"
