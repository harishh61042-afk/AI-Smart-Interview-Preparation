"""Maintainable skill dictionary.

Add a skill by appending one tuple to SKILL_ROWS:
    (canonical name, category, [aliases], "what to learn", "practice idea")
Aliases are matched as whole words (case-insensitive), so "JS" -> JavaScript but
"Java" never matches inside "JavaScript" and "SQL" never matches inside "MySQL".
"""

PROG = "Programming Languages"
FRAME = "Frameworks & Libraries"
DB = "Databases"
TOOLS = "Development Tools"
CLOUD = "Cloud & DevOps"
DATA = "Data Science & AI"
SOFT = "Communication & Soft Skills"

CATEGORIES = [PROG, FRAME, DB, TOOLS, CLOUD, DATA, SOFT]

SKILL_ROWS = [
    # ---- programming languages
    ("Python", PROG, ["python", "python3", "py"], "Python syntax, data structures, functions, OOP and the standard library",
     "Write a command-line expense tracker that stores data in a JSON file"),
    ("Java", PROG, ["java", "core java", "j2ee"], "Java syntax, OOP, collections, exceptions and the JVM basics",
     "Build a library-management console app using classes and collections"),
    ("JavaScript", PROG, ["javascript", "js", "ecmascript", "es6"], "JavaScript fundamentals, DOM, async/await and ES6 features",
     "Build a to-do list in plain JavaScript that saves items in localStorage"),
    ("TypeScript", PROG, ["typescript", "ts"], "TypeScript types, interfaces and generics",
     "Convert a small JavaScript project to TypeScript"),
    ("C", PROG, ["c programming", "c language"], "C pointers, memory management and structs",
     "Implement a linked list and a stack in C"),
    ("C++", PROG, ["c++", "cpp"], "C++ OOP, STL containers and memory management",
     "Solve 10 problems using STL vectors, maps and sets"),
    ("C#", PROG, ["c#", "csharp"], "C# syntax, OOP and LINQ", "Build a small console inventory app with C#"),
    ("Go", PROG, ["golang", "go language"], "Go syntax, goroutines and channels", "Write a concurrent web scraper in Go"),
    ("PHP", PROG, ["php"], "PHP basics and server-side form handling", "Create a simple login system in PHP"),
    ("Kotlin", PROG, ["kotlin"], "Kotlin basics and null safety", "Build a simple Android notes app in Kotlin"),
    ("R", PROG, ["r programming", "rstudio"], "R data frames and ggplot2", "Analyse a public CSV dataset in R"),
    ("Bash", PROG, ["bash", "shell scripting", "shell script"], "Shell scripting basics", "Write a script that backs up a folder daily"),
    # ---- web / frameworks
    ("HTML", FRAME, ["html", "html5"], "Semantic HTML and forms", "Build a responsive portfolio page"),
    ("CSS", FRAME, ["css", "css3"], "CSS layout (flexbox/grid) and responsive design", "Recreate a landing page layout using only CSS"),
    ("Bootstrap", FRAME, ["bootstrap"], "Bootstrap grid and components", "Make a responsive dashboard with Bootstrap"),
    ("React", FRAME, ["react", "reactjs", "react.js"], "React components, props, state and hooks", "Build a weather app with React and a public API"),
    ("Angular", FRAME, ["angular", "angularjs"], "Angular components, services and routing", "Build a CRUD app in Angular"),
    ("Vue.js", FRAME, ["vue", "vuejs", "vue.js"], "Vue components and reactivity", "Build a notes app in Vue"),
    ("Node.js", FRAME, ["node", "nodejs", "node.js"], "Node.js modules, npm and async I/O", "Create a REST API with Node.js"),
    ("Express", FRAME, ["express", "expressjs", "express.js"], "Express routing and middleware", "Build a REST API for a blog with Express"),
    ("Flask", FRAME, ["flask"], "Flask routing, templates, blueprints and SQLAlchemy", "Build a URL shortener with Flask"),
    ("Django", FRAME, ["django"], "Django models, views, templates and the admin site", "Build a blog with user accounts in Django"),
    ("FastAPI", FRAME, ["fastapi"], "FastAPI path operations and Pydantic models", "Create a to-do REST API with FastAPI"),
    ("Spring Boot", FRAME, ["spring boot", "spring", "springboot"], "Spring Boot REST controllers and JPA", "Build a student-records API with Spring Boot"),
    ("REST API", FRAME, ["rest api", "rest apis", "restful", "rest", "api development", "web services"], "REST principles, HTTP methods and status codes",
     "Design and document a small REST API"),
    ("jQuery", FRAME, ["jquery"], "jQuery selectors and AJAX", "Add AJAX form validation using jQuery"),
    # ---- databases
    ("SQL", DB, ["sql", "sql queries", "t-sql", "pl/sql"], "SQL SELECT, JOIN, GROUP BY and subqueries",
     "Write 20 queries on a sample 'employees' database"),
    ("MySQL", DB, ["mysql"], "MySQL installation, schema design and indexes", "Design a normalised schema for an online store in MySQL"),
    ("PostgreSQL", DB, ["postgresql", "postgres"], "PostgreSQL basics and JSON support", "Migrate a small MySQL project to PostgreSQL"),
    ("MongoDB", DB, ["mongodb", "mongo"], "MongoDB documents, collections and aggregation", "Store and query blog posts in MongoDB"),
    ("SQLite", DB, ["sqlite", "sqlite3"], "SQLite basics", "Build a CLI contacts app backed by SQLite"),
    ("Oracle", DB, ["oracle db", "oracle database"], "Oracle SQL basics", "Practise PL/SQL procedures on a sample schema"),
    ("Redis", DB, ["redis"], "Redis caching and data types", "Add Redis caching to a small API"),
    ("NoSQL", DB, ["nosql"], "Differences between SQL and NoSQL stores", "Compare the same dataset in MySQL and MongoDB"),
    # ---- development tools
    ("Git", TOOLS, ["git"], "Git commits, branches, merges and pull requests", "Contribute a small fix to an open-source repository"),
    ("GitHub", TOOLS, ["github", "gitlab", "bitbucket"], "Collaborating with GitHub issues and pull requests", "Host a project on GitHub with a clear README"),
    ("Linux", TOOLS, ["linux", "unix", "ubuntu"], "Linux command line and file permissions", "Set up a small web server on a Linux VM"),
    ("Postman", TOOLS, ["postman"], "Testing APIs with Postman", "Create a Postman collection for your REST API"),
    ("VS Code", TOOLS, ["vs code", "vscode", "visual studio code"], "Editor shortcuts and debugging", "Debug a Python script using breakpoints"),
    ("Jira", TOOLS, ["jira", "agile", "scrum", "kanban"], "Agile/Scrum workflow", "Plan a personal project in sprints on a Kanban board"),
    ("Unit Testing", TOOLS, ["unit testing", "pytest", "junit", "unittest", "test driven development", "tdd"], "Writing unit tests and test fixtures",
     "Add unit tests to an existing project and reach 70% coverage"),
    ("Data Structures", TOOLS, ["data structures", "algorithms", "dsa", "data structures and algorithms"], "Arrays, linked lists, trees, graphs, sorting and searching",
     "Solve 2 easy problems a day on a coding practice site"),
    ("OOP", TOOLS, ["oop", "object oriented", "object-oriented", "object oriented programming"], "Classes, inheritance, polymorphism, encapsulation",
     "Model a parking lot system using OOP"),
    # ---- cloud & devops
    ("AWS", CLOUD, ["aws", "amazon web services", "ec2", "s3"], "AWS core services: EC2, S3, IAM", "Deploy a static site on S3 and a Flask app on EC2"),
    ("Azure", CLOUD, ["azure", "microsoft azure"], "Azure fundamentals", "Deploy a web app to Azure App Service"),
    ("Google Cloud", CLOUD, ["gcp", "google cloud", "google cloud platform"], "GCP fundamentals", "Deploy a container to Cloud Run"),
    ("Docker", CLOUD, ["docker", "containerization", "containers"], "Dockerfiles, images and docker-compose", "Containerise a Flask + MySQL app"),
    ("Kubernetes", CLOUD, ["kubernetes", "k8s"], "Pods, deployments and services", "Run a small app on a local Kubernetes cluster"),
    ("CI/CD", CLOUD, ["ci/cd", "cicd", "jenkins", "github actions", "continuous integration", "continuous deployment"], "Automating build, test and deploy pipelines",
     "Add a GitHub Actions workflow that runs your tests"),
    ("Terraform", CLOUD, ["terraform", "infrastructure as code"], "Infrastructure as code basics", "Provision a VM with Terraform"),
    # ---- data science & AI
    ("Machine Learning", DATA, ["machine learning", "ml", "supervised learning"], "Supervised/unsupervised learning, model evaluation",
     "Train and evaluate a classifier on a public dataset"),
    ("Deep Learning", DATA, ["deep learning", "neural networks", "neural network", "cnn", "rnn"], "Neural network fundamentals", "Train an image classifier on MNIST"),
    ("NLP", DATA, ["nlp", "natural language processing", "text mining"], "Tokenisation, TF-IDF and text classification", "Build a spam classifier using TF-IDF"),
    ("scikit-learn", DATA, ["scikit-learn", "sklearn", "scikit learn"], "scikit-learn pipelines and metrics", "Compare 3 models using cross-validation"),
    ("TensorFlow", DATA, ["tensorflow", "keras"], "TensorFlow/Keras basics", "Train a small Keras model"),
    ("PyTorch", DATA, ["pytorch", "torch"], "PyTorch tensors and training loops", "Re-implement a Keras model in PyTorch"),
    ("Pandas", DATA, ["pandas"], "DataFrames, cleaning and grouping", "Clean and summarise a messy CSV with pandas"),
    ("NumPy", DATA, ["numpy"], "Arrays and vectorised operations", "Implement linear regression from scratch with NumPy"),
    ("Data Analysis", DATA, ["data analysis", "data analytics", "eda", "statistics", "data cleaning"], "Exploratory analysis and basic statistics",
     "Write an exploratory analysis of a public dataset"),
    ("Data Visualization", DATA, ["data visualization", "data visualisation", "matplotlib", "seaborn", "plotly"], "Charts with matplotlib/seaborn", "Build a 5-chart report on a dataset"),
    ("Power BI", DATA, ["power bi", "powerbi"], "Power BI dashboards and DAX basics", "Build a sales dashboard in Power BI"),
    ("Tableau", DATA, ["tableau"], "Tableau worksheets and dashboards", "Publish a public Tableau dashboard"),
    ("Excel", DATA, ["excel", "advanced excel", "spreadsheets"], "Excel formulas, pivot tables", "Build a pivot-table report from raw data"),
    ("Generative AI", DATA, ["generative ai", "genai", "llm", "llms", "large language models", "prompt engineering"], "LLM APIs and prompt design",
     "Build a small Q&A bot that calls an LLM API"),
    # ---- soft skills
    ("Communication", SOFT, ["communication", "communication skills", "verbal communication", "written communication"], "Structuring clear explanations",
     "Record a 2-minute explanation of one of your projects and review it"),
    ("Teamwork", SOFT, ["teamwork", "team player", "collaboration", "collaborative", "cross-functional"], "Working effectively in teams",
     "Join a group project or hackathon team"),
    ("Leadership", SOFT, ["leadership", "led a team", "team lead", "mentoring"], "Leading and mentoring others", "Lead a small study group or project"),
    ("Problem Solving", SOFT, ["problem solving", "problem-solving", "analytical", "analytical skills", "critical thinking"], "Breaking problems into steps",
     "Solve one logic or coding puzzle daily and explain your approach"),
    ("Time Management", SOFT, ["time management", "prioritization", "prioritisation", "multitasking"], "Planning and prioritising work", "Plan a week using time-blocking"),
    ("Adaptability", SOFT, ["adaptability", "adaptable", "flexibility", "quick learner", "fast learner"], "Learning new tools quickly", "Learn and ship a project in an unfamiliar tool"),
]

# Skills in the same group are "related": having one is a partial match for another.
RELATED_GROUPS = [
    {"SQL", "MySQL", "PostgreSQL", "Oracle", "SQLite"},
    {"MongoDB", "NoSQL", "Redis"},
    {"React", "Angular", "Vue.js", "jQuery"},
    {"Flask", "Django", "FastAPI"},
    {"Node.js", "Express"},
    {"Java", "C#", "C++", "Spring Boot"},
    {"AWS", "Azure", "Google Cloud"},
    {"Docker", "Kubernetes"},
    {"TensorFlow", "PyTorch", "Deep Learning"},
    {"Machine Learning", "scikit-learn", "Deep Learning"},
    {"Pandas", "NumPy", "Data Analysis"},
    {"Power BI", "Tableau", "Data Visualization", "Excel"},
    {"Git", "GitHub"},
    {"HTML", "CSS", "Bootstrap"},
    {"JavaScript", "TypeScript"},
    {"REST API", "Postman", "FastAPI", "Flask", "Express"},
    {"Python", "R"},
]

# Owning the key skill implies the listed skills (MySQL users know SQL)
IMPLIES = {"MySQL": ["SQL"], "PostgreSQL": ["SQL"], "SQLite": ["SQL"], "Oracle": ["SQL"],
           "Flask": ["REST API"], "Django": ["REST API"], "FastAPI": ["REST API"], "Express": ["REST API"],
           "Spring Boot": ["REST API"], "scikit-learn": ["Machine Learning"], "GitHub": ["Git"],
           "React": ["JavaScript", "HTML", "CSS"], "Bootstrap": ["CSS"], "pytest": ["Unit Testing"]}

# Default skills used to personalise a role when nothing else is known
ROLE_SKILLS = {
    "python developer": ["Python", "Flask", "Django", "SQL", "REST API", "Git", "OOP"],
    "full stack developer": ["JavaScript", "HTML", "CSS", "React", "Node.js", "SQL", "REST API", "Git"],
    "frontend developer": ["HTML", "CSS", "JavaScript", "React", "Git", "Bootstrap"],
    "backend developer": ["Python", "SQL", "REST API", "Docker", "Git", "Data Structures"],
    "java developer": ["Java", "Spring Boot", "SQL", "OOP", "REST API", "Git"],
    "data analyst": ["SQL", "Excel", "Python", "Pandas", "Data Visualization", "Power BI"],
    "data scientist": ["Python", "Machine Learning", "Pandas", "NumPy", "scikit-learn", "Data Analysis"],
    "machine learning engineer": ["Python", "Machine Learning", "Deep Learning", "scikit-learn", "TensorFlow", "NumPy"],
    "devops engineer": ["Linux", "Docker", "Kubernetes", "CI/CD", "AWS", "Git", "Bash"],
    "software engineer": ["Data Structures", "OOP", "Git", "SQL", "Python", "Unit Testing"],
    "web developer": ["HTML", "CSS", "JavaScript", "Git", "REST API", "Bootstrap"],
}

SOFT_REQUIRED_HINTS = ("required", "must", "mandatory", "essential", "proficient", "strong", "expert", "minimum", "need")
OPTIONAL_HINTS = ("nice to have", "good to have", "preferred", "plus", "bonus", "optional", "desirable", "advantage")
