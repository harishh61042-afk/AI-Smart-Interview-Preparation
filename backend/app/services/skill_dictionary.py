"""Maintainable skill dictionary: canonical names, aliases, categories and learning hints.

To add a skill, add one line to `_SKILL_ROWS`. Aliases are matched as whole tokens
(case-insensitive), so "js" matches "JS" but not "json" or "node.js"'s ".js" suffix.
A few one-letter names (C, R) are matched case-sensitively and only in safe forms.
"""
import re

CAT_LANG = "Programming Languages"
CAT_FW = "Frameworks & Libraries"
CAT_DB = "Databases"
CAT_TOOLS = "Development Tools"
CAT_CLOUD = "Cloud & DevOps"
CAT_DS = "Data Science & AI"
CAT_SOFT = "Communication & Soft Skills"

CATEGORY_ORDER = [CAT_LANG, CAT_FW, CAT_DB, CAT_TOOLS, CAT_CLOUD, CAT_DS, CAT_SOFT]

# (canonical name, category, [aliases]) - the canonical name is always an alias too.
_SKILL_ROWS = [
    # Programming languages
    ("Python", CAT_LANG, ["python3", "python 3"]),
    ("Java", CAT_LANG, ["core java", "java se", "java 8", "java 11", "java 17"]),
    ("JavaScript", CAT_LANG, ["js", "es6", "ecmascript", "vanilla js"]),
    ("TypeScript", CAT_LANG, []),
    ("C++", CAT_LANG, ["cpp"]),
    ("C#", CAT_LANG, ["csharp", "c sharp"]),
    ("Go", CAT_LANG, ["golang"]),
    ("Rust", CAT_LANG, []),
    ("PHP", CAT_LANG, []),
    ("Ruby", CAT_LANG, []),
    ("Kotlin", CAT_LANG, []),
    ("Swift", CAT_LANG, []),
    ("Scala", CAT_LANG, []),
    ("MATLAB", CAT_LANG, []),
    ("R", CAT_LANG, ["r programming", "rstudio"]),
    ("C", CAT_LANG, ["c programming", "c language"]),
    ("SQL", CAT_LANG, ["structured query language", "t-sql", "tsql", "pl/sql"]),
    ("HTML", CAT_LANG, ["html5"]),
    ("CSS", CAT_LANG, ["css3"]),
    ("Bash", CAT_LANG, ["shell scripting", "shell script", "shell scripts"]),
    # Frameworks and libraries
    ("Flask", CAT_FW, []),
    ("Django", CAT_FW, ["django rest framework", "drf"]),
    ("FastAPI", CAT_FW, ["fast api"]),
    ("React", CAT_FW, ["react.js", "reactjs", "react js"]),
    ("Angular", CAT_FW, ["angularjs", "angular.js"]),
    ("Vue.js", CAT_FW, ["vue", "vuejs", "vue js"]),
    ("Next.js", CAT_FW, ["nextjs", "next js"]),
    ("Node.js", CAT_FW, ["nodejs", "node js"]),
    ("Express.js", CAT_FW, ["expressjs", "express js"]),
    ("Spring Boot", CAT_FW, ["spring framework", "spring mvc"]),
    ("Bootstrap", CAT_FW, ["bootstrap 5"]),
    ("Tailwind CSS", CAT_FW, ["tailwind", "tailwindcss"]),
    ("jQuery", CAT_FW, []),
    (".NET", CAT_FW, ["dotnet", "asp.net", "asp.net core"]),
    ("REST APIs", CAT_FW, ["restful", "rest api", "restful api", "restful apis", "web services", "api development"]),
    ("GraphQL", CAT_FW, []),
    ("SQLAlchemy", CAT_FW, ["orm", "hibernate", "jpa"]),
    ("Unit Testing", CAT_FW, ["pytest", "unittest", "junit", "jest", "unit tests", "tdd", "test-driven development", "test driven development", "selenium", "test automation"]),
    # Databases
    ("MySQL", CAT_DB, []),
    ("PostgreSQL", CAT_DB, ["postgres", "psql"]),
    ("MongoDB", CAT_DB, ["mongo"]),
    ("SQLite", CAT_DB, []),
    ("SQL Server", CAT_DB, ["mssql", "ms sql", "microsoft sql server"]),
    ("Oracle DB", CAT_DB, ["oracle database", "oracle db", "oracle sql"]),
    ("Redis", CAT_DB, []),
    ("Firebase", CAT_DB, ["firestore"]),
    ("DynamoDB", CAT_DB, []),
    ("Elasticsearch", CAT_DB, ["elastic search", "opensearch"]),
    ("Database Design", CAT_DB, ["data modeling", "data modelling", "normalization", "normalisation", "er diagram", "er diagrams", "erd", "dbms", "rdbms"]),
    # Development tools
    ("Git", CAT_TOOLS, ["github", "gitlab", "bitbucket", "version control"]),
    ("Linux", CAT_TOOLS, ["unix", "ubuntu"]),
    ("Postman", CAT_TOOLS, []),
    ("Jira", CAT_TOOLS, []),
    ("Figma", CAT_TOOLS, []),
    ("Agile", CAT_TOOLS, ["scrum", "kanban", "agile methodology", "agile methodologies"]),
    ("Data Structures & Algorithms", CAT_TOOLS, ["data structures", "data structure", "algorithms", "dsa", "algorithm design"]),
    ("Object-Oriented Programming", CAT_TOOLS, ["oop", "oops", "object oriented", "object-oriented", "design patterns"]),
    ("System Design", CAT_TOOLS, ["software architecture", "low level design", "high level design"]),
    ("VS Code", CAT_TOOLS, ["visual studio code"]),
    # Cloud and DevOps
    ("AWS", CAT_CLOUD, ["amazon web services", "ec2", "amazon s3"]),
    ("Azure", CAT_CLOUD, ["microsoft azure"]),
    ("Google Cloud", CAT_CLOUD, ["gcp", "google cloud platform"]),
    ("Docker", CAT_CLOUD, ["containers", "containerization", "containerisation", "dockerfile"]),
    ("Kubernetes", CAT_CLOUD, ["k8s"]),
    ("CI/CD", CAT_CLOUD, ["cicd", "ci cd", "continuous integration", "continuous delivery", "continuous deployment", "jenkins", "github actions", "gitlab ci"]),
    ("Terraform", CAT_CLOUD, ["infrastructure as code", "iac"]),
    ("Microservices", CAT_CLOUD, ["micro-services", "microservice"]),
    ("DevOps", CAT_CLOUD, []),
    # Data science and AI
    ("Machine Learning", CAT_DS, ["ml", "supervised learning", "unsupervised learning", "predictive modeling", "predictive modelling"]),
    ("Deep Learning", CAT_DS, ["neural networks", "neural network", "cnn", "rnn", "lstm"]),
    ("NLP", CAT_DS, ["natural language processing", "text mining"]),
    ("Computer Vision", CAT_DS, ["image processing", "opencv"]),
    ("Generative AI", CAT_DS, ["genai", "llm", "llms", "large language models", "large language model", "prompt engineering", "openai api"]),
    ("Pandas", CAT_DS, []),
    ("NumPy", CAT_DS, []),
    ("scikit-learn", CAT_DS, ["sklearn", "scikit learn"]),
    ("TensorFlow", CAT_DS, []),
    ("PyTorch", CAT_DS, ["torch"]),
    ("Keras", CAT_DS, []),
    ("Data Analysis", CAT_DS, ["data analytics", "exploratory data analysis", "eda", "data cleaning"]),
    ("Data Visualization", CAT_DS, ["data visualisation", "matplotlib", "seaborn", "tableau", "power bi", "powerbi", "plotly"]),
    ("Statistics", CAT_DS, ["statistical analysis", "statistical modeling", "hypothesis testing"]),
    ("Big Data", CAT_DS, ["spark", "pyspark", "hadoop", "apache spark", "kafka"]),
    ("ETL", CAT_DS, ["data pipelines", "data pipeline", "etl pipelines"]),
    # Soft skills
    ("Communication", CAT_SOFT, ["communication skills", "verbal communication", "written communication", "interpersonal skills", "interpersonal"]),
    ("Teamwork", CAT_SOFT, ["team player", "collaboration", "collaborative", "work in teams", "cross-functional", "team collaboration"]),
    ("Leadership", CAT_SOFT, ["team lead", "led a team", "mentoring", "mentored", "team leadership"]),
    ("Problem Solving", CAT_SOFT, ["problem-solving", "analytical skills", "analytical thinking", "troubleshooting", "debugging"]),
    ("Time Management", CAT_SOFT, ["time-management", "prioritization", "prioritisation", "meeting deadlines"]),
    ("Adaptability", CAT_SOFT, ["adaptable", "quick learner", "fast learner", "learning agility"]),
    ("Critical Thinking", CAT_SOFT, []),
    ("Creativity", CAT_SOFT, ["creative thinking", "innovation", "innovative"]),
    ("Presentation Skills", CAT_SOFT, ["public speaking", "presentations", "presenting"]),
    ("Attention to Detail", CAT_SOFT, ["detail-oriented", "detail oriented"]),
]

# Skills that count as "related / partially matched" when the exact one is missing.
RELATED_GROUPS = [
    {"SQL", "MySQL", "PostgreSQL", "SQLite", "SQL Server", "Oracle DB", "Database Design"},
    {"React", "Angular", "Vue.js", "Next.js"},
    {"Flask", "Django", "FastAPI"},
    {"AWS", "Azure", "Google Cloud"},
    {"TensorFlow", "PyTorch", "Keras"},
    {"Java", "Kotlin", "Scala", "Spring Boot"},
    {"MongoDB", "Redis", "DynamoDB", "Firebase", "Elasticsearch"},
    {"Docker", "Kubernetes", "Microservices"},
    {"JavaScript", "TypeScript", "Node.js", "Express.js"},
    {"Machine Learning", "Deep Learning", "scikit-learn", "NLP", "Computer Vision", "Generative AI"},
    {"Pandas", "NumPy", "Data Analysis", "Data Visualization", "Statistics"},
    {"C", "C++", "C#"},
    {"Communication", "Presentation Skills", "Teamwork", "Leadership"},
    {"CI/CD", "DevOps", "Docker", "Terraform"},
    {"HTML", "CSS", "Bootstrap", "Tailwind CSS"},
    {"Problem Solving", "Critical Thinking", "Data Structures & Algorithms"},
]

# Skill-specific learning hints. Skills not listed here fall back to category templates.
LEARNING = {
    "Python": ("Python fundamentals: data types, functions, OOP, file I/O, virtual environments", "Write a command-line expense tracker that saves data to a JSON file."),
    "Java": ("Core Java: OOP, collections, exceptions, streams", "Build a console library-management system using collections and interfaces."),
    "JavaScript": ("JavaScript fundamentals: scope, closures, promises, async/await, DOM", "Build a to-do list web app that stores items in localStorage."),
    "TypeScript": ("TypeScript basics: types, interfaces, generics", "Convert a small JavaScript project to TypeScript."),
    "SQL": ("SQL fundamentals: SELECT, JOINs, GROUP BY, subqueries, indexes", "Design a student-courses database and answer ten reporting questions with queries."),
    "MySQL": ("MySQL: schema design, joins, indexes, transactions", "Create a shop database with orders and products and write reporting queries."),
    "PostgreSQL": ("PostgreSQL: relational design, window functions, indexes", "Re-create a small MySQL project on PostgreSQL and compare the differences."),
    "MongoDB": ("MongoDB: documents, collections, queries, aggregation pipeline", "Store blog posts and comments in MongoDB and write aggregation queries."),
    "Flask": ("Flask: routing, templates, forms, blueprints, SQLAlchemy", "Build a note-taking app with login and CRUD operations."),
    "Django": ("Django: models, views, templates, admin, ORM", "Build a polling application following the official tutorial, then add user accounts."),
    "FastAPI": ("FastAPI: path operations, Pydantic models, dependency injection", "Create a REST API for a book catalogue with automatic OpenAPI docs."),
    "React": ("React: components, props, state, hooks, routing", "Build a weather dashboard that fetches data from a public API."),
    "Node.js": ("Node.js: modules, event loop, npm, building HTTP servers", "Build a small REST API with Express and a JSON file store."),
    "REST APIs": ("REST design: resources, HTTP verbs, status codes, authentication", "Design and document a CRUD API, then test every endpoint with Postman."),
    "Git": ("Git: commits, branches, merging, pull requests", "Put an existing project on GitHub and practise feature branches with pull requests."),
    "Docker": ("Docker: images, containers, volumes, docker-compose", "Containerise a Flask app with its database using docker-compose."),
    "Kubernetes": ("Kubernetes: pods, deployments, services", "Deploy a containerised app to a local cluster (minikube or kind)."),
    "AWS": ("AWS core services: EC2, S3, IAM, RDS", "Host a static website on S3 and a small API on EC2 using the free tier."),
    "Linux": ("Linux command line: files, permissions, processes, pipes", "Write a shell script that backs up a folder and logs the result."),
    "Machine Learning": ("Machine learning basics: regression, classification, evaluation metrics", "Train and evaluate a classifier on a public dataset such as Iris or Titanic."),
    "Deep Learning": ("Neural networks: layers, backpropagation, CNNs", "Train an image classifier on MNIST and plot its accuracy."),
    "Pandas": ("Pandas: DataFrames, filtering, groupby, merging", "Clean a messy CSV file and summarise it with groupby."),
    "NumPy": ("NumPy: arrays, broadcasting, vectorised operations", "Re-implement a simple linear regression using only NumPy."),
    "Data Structures & Algorithms": ("Arrays, linked lists, stacks, queues, trees, graphs, sorting and searching", "Solve ten easy problems per data structure and explain each solution aloud."),
    "Object-Oriented Programming": ("OOP: classes, inheritance, polymorphism, encapsulation, abstraction", "Model a parking-lot system with classes and write down your design choices."),
    "System Design": ("System design basics: scaling, caching, load balancing, databases", "Sketch the architecture of a URL shortener and explain the trade-offs."),
    "CI/CD": ("CI/CD: automated tests, build pipelines, deployments", "Add a GitHub Actions workflow that runs tests on every push."),
    "Unit Testing": ("Unit testing: fixtures, assertions, mocking, test coverage", "Write tests for a small calculator module until every function is covered."),
    "HTML": ("HTML5 semantics, forms and accessibility", "Build a responsive personal portfolio page using semantic HTML."),
    "CSS": ("CSS: box model, flexbox, grid, responsive design", "Re-create a landing page layout using only flexbox and grid."),
    "Communication": ("Structured communication: explaining technical ideas simply", "Record a 2-minute explanation of one of your projects and review it."),
    "Teamwork": ("Collaboration practices: code reviews, pair programming, shared repositories", "Contribute to a group or open-source repository using pull requests."),
    "Problem Solving": ("Problem decomposition and debugging strategies", "Pick a bug from one of your projects and write up how you isolated it."),
}

_CATEGORY_LEARNING = {
    CAT_LANG: ("{s} fundamentals from the official documentation", "Write three small programs in {s} that read input, process data and print results."),
    CAT_FW: ("{s}: official tutorial, project structure and core concepts", "Build a small CRUD application with {s} and deploy it locally."),
    CAT_DB: ("{s}: data modelling, querying and indexing basics", "Design a small schema in {s} and write queries for five real questions."),
    CAT_TOOLS: ("{s}: core workflow and best practices", "Use {s} in one of your existing projects and document what you learned."),
    CAT_CLOUD: ("{s}: core concepts and a hands-on first deployment", "Deploy a sample application using {s} and write down the steps."),
    CAT_DS: ("{s}: core concepts with hands-on notebooks", "Apply {s} to a public dataset and summarise your findings in a notebook."),
    CAT_SOFT: ("Practising {s} in technical settings", "Prepare two real examples from your studies or projects that show {s}, using the STAR method."),
}

_ROLE_RELEVANCE = {
    CAT_LANG: "is a core language requirement in the job description",
    CAT_FW: "is a framework or library the role is expected to use day to day",
    CAT_DB: "is needed to store and query application data for this role",
    CAT_TOOLS: "is a working practice or tool used by the team in this role",
    CAT_CLOUD: "relates to deploying and operating software for this role",
    CAT_DS: "supports the data and AI work described for this role",
    CAT_SOFT: "is a behavioural skill the employer highlights for this role",
}


# ----- compiled matching -----------------------------------------------------------
_BOUNDARY_BEFORE = r"(?<![A-Za-z0-9+#.\-])"
_BOUNDARY_AFTER = r"(?![A-Za-z0-9+#])"


def _alias_pattern(alias):
    esc = re.escape(alias).replace(r"\ ", r"[\s\-]+")
    return _BOUNDARY_BEFORE + esc + _BOUNDARY_AFTER


def _build():
    skills, patterns = {}, []
    for name, cat, aliases in _SKILL_ROWS:
        skills[name] = {"category": cat, "aliases": [name] + list(aliases)}
        if name == "C":
            # case-sensitive and only as a standalone token such as "C, C++" or "C programming"
            patterns.append((name, re.compile(r"(?<![A-Za-z0-9+#.\-])C(?![A-Za-z0-9+#.\-])(?!\s+[a-z])")))
            for a in aliases:
                patterns.append((name, re.compile(_alias_pattern(a), re.I)))
            continue
        if name == "R":
            for a in aliases:
                patterns.append((name, re.compile(_alias_pattern(a), re.I)))
            continue
        if name == "Go":
            patterns.append((name, re.compile(_alias_pattern("golang"), re.I)))
            patterns.append((name, re.compile(r"(?<![A-Za-z0-9+#.\-])Go(?=\s*(?:,|/|programming|language|\)))")))
            continue
        for a in skills[name]["aliases"]:
            patterns.append((name, re.compile(_alias_pattern(a), re.I)))
    return skills, patterns


SKILLS, _PATTERNS = _build()
ALL_SKILL_NAMES = list(SKILLS)


def skill_category(name):
    return SKILLS[name]["category"] if name in SKILLS else CAT_TOOLS


def find_skills(text):
    """Return {canonical skill: [character positions]} for every skill mentioned."""
    found = {}
    if not text:
        return found
    for name, pattern in _PATTERNS:
        for m in pattern.finditer(text):
            found.setdefault(name, []).append(m.start())
    for name in found:
        found[name] = sorted(set(found[name]))
    return found


def group_by_category(skill_names):
    out = {}
    for name in skill_names:
        out.setdefault(skill_category(name), []).append(name)
    return {cat: sorted(out[cat]) for cat in CATEGORY_ORDER if cat in out}


def related_skills(skill, owned):
    """Owned skills that belong to the same related group as `skill` (excluding itself)."""
    hits = []
    for group in RELATED_GROUPS:
        if skill in group:
            hits.extend(sorted(s for s in group if s in owned and s != skill))
    seen = []
    for h in hits:
        if h not in seen:
            seen.append(h)
    return seen


def learning_hint(skill):
    """(learning topic, practice idea, role relevance sentence) for one skill."""
    cat = skill_category(skill)
    if skill in LEARNING:
        topic, practice = LEARNING[skill]
    else:
        topic_t, practice_t = _CATEGORY_LEARNING[cat]
        topic, practice = topic_t.format(s=skill), practice_t.format(s=skill)
    return topic, practice, _ROLE_RELEVANCE[cat]
