"""Local interview question bank used when no AI provider is configured.

Technical entry: (topic, difficulty, question, key_concepts, expected_answer, follow_up)
  - key_concepts: list of strings; "a|b" means either word/phrase counts as covering the concept.
HR / behavioral entries: (topic, difficulty, question, key_concepts, tips_answer, follow_up)
"""

T = []  # technical
def t(topic, diff, q, concepts, expected, follow=""):
    T.append({"topic": topic, "difficulty": diff, "text": q, "key_concepts": concepts, "expected_answer": expected,
              "follow_up": follow, "qtype": "technical"})

# ---------------------------------------------------------------- Python
t("Python", "beginner", "What is the difference between a list and a tuple in Python?",
  ["mutable", "immutable", "tuple", "list", "square brackets|brackets|[]", "performance|faster|memory|hashable"],
  "A list is mutable - you can add, remove or change items - while a tuple is immutable once created. Tuples are slightly faster, use less memory and can be used as dictionary keys because they are hashable. Use lists for collections that change and tuples for fixed records such as coordinates.",
  "When would you choose a tuple over a list in a real project?")
t("Python", "beginner", "Explain how a dictionary works in Python and give a use case.",
  ["key", "value", "hash|hashing|hash table", "unique", "lookup|o(1)|constant time", "example|use case|count"],
  "A dictionary stores key-value pairs using a hash table, so lookups, inserts and deletes are on average O(1). Keys must be unique and hashable. A common use case is counting word frequencies or mapping user IDs to user objects.",
  "What happens when two keys have the same hash?")
t("Python", "intermediate", "What are decorators in Python and when would you use one?",
  ["function", "wrap|wraps|wrapper", "modify|extend|add behaviour|behavior", "@", "logging|authentication|timing|cache"],
  "A decorator is a function that takes another function and returns a new function that wraps or extends its behaviour without changing its code. It is applied with the @ syntax. Typical uses are logging, timing, authentication checks (like Flask's login_required) and caching.",
  "How would you write a decorator that measures execution time?")
t("Python", "intermediate", "What is the difference between a shallow copy and a deep copy?",
  ["shallow", "deep", "reference|references", "nested", "copy.deepcopy|deepcopy|copy module", "independent|separate"],
  "A shallow copy creates a new container but the nested objects are still shared by reference, so changing a nested object affects both. A deep copy recursively copies everything so the copy is fully independent. Use copy.copy for shallow and copy.deepcopy for deep copies.",
  "What would happen if you shallow-copied a list of lists and modified an inner list?")
t("Python", "advanced", "Explain generators and the yield keyword. How do they differ from returning a list?",
  ["lazy|lazily|on demand", "yield", "memory", "iterator|iterate", "state|pause|resume", "large|stream"],
  "A generator function uses yield to produce values one at a time and pauses its state between calls, so values are computed lazily. It uses far less memory than building a full list and is ideal for large or streaming data. A list computes and stores everything up front.",
  "How does a generator expression differ from a list comprehension?")
t("OOP", "beginner", "What are the four pillars of object-oriented programming?",
  ["encapsulation", "abstraction", "inheritance", "polymorphism"],
  "Encapsulation bundles data and methods and hides internal state; abstraction exposes only essential behaviour; inheritance lets a class reuse another class's features; polymorphism lets the same interface behave differently for different types.",
  "Give a real-world example of polymorphism in code.")
t("OOP", "intermediate", "What is the difference between an abstract class and an interface?",
  ["abstract", "interface", "method", "implement|implementation", "multiple inheritance|multiple", "contract"],
  "An abstract class can hold both implemented and abstract methods and state, and is used as a partial base for related classes. An interface defines only a contract of methods that implementing classes must provide, and a class can implement many interfaces.",
  "When would you prefer an interface over an abstract class?")
t("Data Structures", "beginner", "What is the difference between a stack and a queue?",
  ["lifo|last in first out", "fifo|first in first out", "push", "pop", "enqueue|dequeue", "example"],
  "A stack is LIFO - last in, first out - with push and pop at one end, used for undo features and function calls. A queue is FIFO - first in, first out - with enqueue at the back and dequeue at the front, used for task scheduling and BFS.",
  "How would you implement a queue using two stacks?")
t("Data Structures", "intermediate", "Compare an array and a linked list. When would you use each?",
  ["contiguous|continuous", "index|random access", "insertion|insert", "pointer|node", "memory", "o(1)|o(n)|time complexity"],
  "Arrays store elements contiguously and give O(1) random access but costly insertion/deletion in the middle. Linked lists use nodes with pointers, giving O(1) insertion/deletion when the node is known but O(n) access. Use arrays for fast indexed reads and linked lists for frequent insertions.",
  "Why is a dynamic array append amortised O(1)?")
t("Data Structures", "advanced", "Explain how a hash table handles collisions.",
  ["hash function", "collision", "chaining|linked list", "open addressing|probing", "load factor", "resize|rehash"],
  "A hash table maps keys to buckets with a hash function. When two keys land in the same bucket (a collision) it can use chaining (a list per bucket) or open addressing (probing for the next free slot). As the load factor grows the table is resized and rehashed to keep operations near O(1).",
  "What makes a good hash function?")
# ---------------------------------------------------------------- Java
t("Java", "beginner", "What is the difference between JDK, JRE and JVM?",
  ["jvm", "jre", "jdk", "bytecode", "compiler|javac", "runtime"],
  "The JVM executes Java bytecode. The JRE contains the JVM plus the libraries needed to run programs. The JDK contains the JRE plus development tools such as the javac compiler.",
  "Why is Java called platform independent?")
t("Java", "intermediate", "What is the difference between an ArrayList and a LinkedList in Java?",
  ["array|dynamic array", "linked|node", "random access|get", "insertion|insert|delete", "memory", "o(1)|o(n)"],
  "ArrayList is backed by a dynamic array: fast random access, slower inserts/removals in the middle. LinkedList uses doubly linked nodes: fast insert/remove when you have the position, slow access by index and more memory per element. ArrayList is usually the better default.",
  "How does HashMap work internally in Java?")
# ---------------------------------------------------------------- JavaScript
t("JavaScript", "beginner", "What is the difference between var, let and const in JavaScript?",
  ["scope", "function scope|function-scoped", "block", "hoisting|hoisted", "reassign|reassignment", "const"],
  "var is function-scoped and hoisted; let and const are block-scoped. let can be reassigned, const cannot be reassigned (though an object it points to can be mutated). Prefer const by default and let when reassignment is needed.",
  "What is the temporal dead zone?")
t("JavaScript", "intermediate", "Explain closures in JavaScript with an example.",
  ["function", "scope|lexical", "outer|enclosing", "remember|access|retain", "example|counter", "private|state"],
  "A closure is a function that remembers variables from its outer (lexical) scope even after the outer function has finished. For example, a makeCounter() function returns an inner function that increments a private count variable. Closures are used for data privacy and callbacks.",
  "What problems can closures cause inside loops?")
t("JavaScript", "advanced", "How do promises and async/await work, and how do they relate to the event loop?",
  ["promise", "async", "await", "event loop", "callback", "microtask|queue|non-blocking|asynchronous", "then|catch|error"],
  "A promise represents a future value that resolves or rejects. async/await is syntax on top of promises that makes asynchronous code read sequentially. JavaScript is single-threaded; the event loop runs queued callbacks and microtasks (promise continuations) when the call stack is empty, so I/O does not block.",
  "What is the difference between Promise.all and Promise.allSettled?")
t("HTML", "beginner", "What is semantic HTML and why does it matter?",
  ["semantic", "header|nav|article|section|footer", "accessibility|screen reader", "seo|search engine", "meaning", "div"],
  "Semantic HTML uses elements that describe their meaning (header, nav, article, section, footer) instead of generic divs. It improves accessibility for screen readers, SEO and code readability.",
  "How would you make a form accessible?")
t("CSS", "beginner", "Explain the CSS box model.",
  ["content", "padding", "border", "margin", "box-sizing", "width"],
  "Every element is a box made of content, padding, border and margin from the inside out. With box-sizing: border-box the width includes padding and border, which makes layouts easier to predict.",
  "When would you use flexbox versus grid?")
t("React", "intermediate", "What is the difference between props and state in React?",
  ["props", "state", "immutable|read-only|read only", "parent", "usestate|hook", "rerender|re-render|update"],
  "Props are read-only inputs passed from a parent to a child. State is data owned and managed inside a component that can change over time using useState; changing state triggers a re-render. Data flows down through props.",
  "How would you share state between sibling components?")
t("Node.js", "intermediate", "How does Node.js handle concurrent requests with a single thread?",
  ["event loop", "non-blocking|asynchronous", "single thread|single-threaded", "callback|promise", "i/o", "libuv|thread pool|worker"],
  "Node.js runs JavaScript on a single thread with an event loop. I/O operations are non-blocking and delegated to the system (libuv thread pool), and their callbacks/promises run when ready, so many requests can be in flight without one thread per request. CPU-heavy work should go to worker threads.",
  "What happens if you run a heavy synchronous loop in a request handler?")
# ---------------------------------------------------------------- Databases
t("SQL", "beginner", "What is the difference between INNER JOIN and LEFT JOIN?",
  ["inner join", "left join", "matching|match", "null", "all rows|all records", "left table"],
  "INNER JOIN returns only rows that have matching values in both tables. LEFT JOIN returns all rows from the left table plus matching rows from the right; where there is no match the right-side columns are NULL.",
  "How would you find customers who have never placed an order?")
t("SQL", "beginner", "What is a primary key and how is it different from a foreign key?",
  ["unique", "primary key", "foreign key", "null", "reference|references", "relationship|integrity"],
  "A primary key uniquely identifies each row and cannot be NULL. A foreign key is a column that references the primary key of another table to enforce referential integrity and model relationships.",
  "What happens if you delete a row that is referenced by a foreign key?")
t("SQL", "intermediate", "What is database normalisation and why is it used?",
  ["redundancy|duplicate|duplication", "1nf|first normal form", "2nf|second normal form", "3nf|third normal form", "anomaly|anomalies|consistency", "table"],
  "Normalisation organises data into related tables to reduce redundancy and avoid update, insert and delete anomalies. First, second and third normal forms progressively remove repeating groups, partial dependencies and transitive dependencies. Sometimes tables are denormalised on purpose for read performance.",
  "Give an example of a table that violates 3NF.")
t("SQL", "intermediate", "What is an index and what are its trade-offs?",
  ["index", "faster|speed|performance", "read|select|query", "write|insert|update", "storage|space|memory", "b-tree|b tree"],
  "An index is a data structure (often a B-tree) that lets the database find rows without scanning the whole table, speeding up reads and joins. The trade-offs are extra storage and slower inserts/updates because indexes must be maintained.",
  "How would you decide which columns to index?")
t("MySQL", "intermediate", "What are ACID properties in a database transaction?",
  ["atomicity|atomic", "consistency|consistent", "isolation|isolated", "durability|durable", "transaction", "commit|rollback"],
  "ACID stands for Atomicity (all or nothing), Consistency (valid state before and after), Isolation (concurrent transactions do not interfere) and Durability (committed data survives failures). Transactions use COMMIT and ROLLBACK.",
  "What isolation levels does MySQL support?")
t("MongoDB", "intermediate", "When would you choose MongoDB over a relational database?",
  ["document", "schema|schemaless|flexible", "json|bson", "scal|horizontal", "relational|join", "unstructured|nested"],
  "MongoDB stores flexible JSON-like documents without a fixed schema, scales horizontally, and suits rapidly changing or nested data. A relational database is better when you need strong relationships, joins and ACID transactions across many tables.",
  "How do you model relationships in MongoDB?")
# ---------------------------------------------------------------- Frameworks / web
t("Flask", "beginner", "What is Flask and how is it different from Django?",
  ["micro|lightweight|minimal", "django", "batteries|orm|admin", "flexible|choose", "routing|route", "jinja|template"],
  "Flask is a lightweight micro-framework that provides routing, Jinja2 templating and the request/response cycle, leaving choices such as ORM and authentication to extensions. Django is full-stack with a built-in ORM, admin and authentication, so it is more opinionated.",
  "Which would you choose for a small API and why?")
t("Flask", "intermediate", "What are Flask blueprints and why are they useful?",
  ["blueprint", "modular|organise|organize|structure", "route|routes", "register", "large|application factory|reuse", "url prefix|prefix"],
  "Blueprints let you split an application into reusable modules, each with its own routes, templates and static files, which are registered on the app (optionally with a URL prefix). They keep large Flask projects organised and work well with the application-factory pattern.",
  "How does the application factory pattern help testing?")
t("Django", "intermediate", "Explain Django's MTV architecture.",
  ["model", "template", "view", "url", "orm", "request"],
  "MTV stands for Model-Template-View. Models define the database schema through the ORM, views contain request-handling logic, and templates render HTML. The URL configuration routes a request to the right view.",
  "How do Django migrations work?")
t("REST API", "beginner", "What are the main HTTP methods used in a REST API and what do they do?",
  ["get", "post", "put", "delete", "patch", "status code|200|404|201", "stateless|resource"],
  "GET reads a resource, POST creates one, PUT replaces it, PATCH partially updates it and DELETE removes it. Responses use status codes like 200, 201, 400, 404 and 500. REST is stateless and resource-oriented.",
  "What is the difference between PUT and PATCH?")
t("REST API", "intermediate", "How would you secure a REST API?",
  ["authentication|token|jwt|oauth", "authorization|permission|role", "https|tls|ssl", "validation|validate|sanitize|sanitise", "rate limit|rate limiting", "cors|csrf"],
  "Use HTTPS, authenticate clients with tokens (JWT/OAuth), authorise per resource and role, validate and sanitise all input, apply rate limiting, configure CORS properly and avoid exposing secrets or stack traces.",
  "What is the difference between authentication and authorisation?")
t("Security", "intermediate", "What are SQL injection and XSS, and how do you prevent them?",
  ["sql injection", "xss|cross-site scripting", "parameterized|parameterised|prepared|orm", "escape|escaping|sanitize|sanitise", "input", "validation|validate"],
  "SQL injection inserts malicious SQL through user input; prevent it with parameterised queries or an ORM. XSS injects scripts into pages viewed by others; prevent it by escaping output, validating input and using a Content Security Policy.",
  "How does Jinja2 help against XSS?")
# ---------------------------------------------------------------- Tools / cloud
t("Git", "beginner", "What is the difference between git merge and git rebase?",
  ["merge", "rebase", "history", "commit", "linear", "branch", "conflict"],
  "Merge combines branches with a merge commit and keeps history as it happened. Rebase replays your commits on top of another branch to produce a linear history, rewriting commits. Do not rebase shared public branches.",
  "How do you resolve a merge conflict?")
t("Docker", "intermediate", "What is Docker and how is a container different from a virtual machine?",
  ["container", "image", "virtual machine|vm", "kernel", "lightweight|light", "isolation|isolated", "dockerfile"],
  "Docker packages an application and its dependencies into an image that runs as an isolated container. Containers share the host OS kernel, so they are much lighter and faster to start than virtual machines, which each run a full guest OS.",
  "What is the purpose of a Dockerfile and docker-compose?")
t("AWS", "intermediate", "Explain what EC2 and S3 are in AWS.",
  ["ec2", "s3", "virtual server|virtual machine|instance", "object storage|bucket", "iam", "scal"],
  "EC2 provides resizable virtual servers (instances) in the cloud. S3 is object storage organised in buckets for files, backups and static websites. IAM controls who can access them.",
  "How would you host a static website on AWS?")
t("Linux", "beginner", "What do the Linux commands chmod, grep and ls do?",
  ["chmod", "permission|permissions", "grep", "search|pattern", "ls", "list|directory"],
  "chmod changes file permissions, grep searches text for a pattern, and ls lists directory contents. Together they are core tools for navigating and inspecting a Linux system.",
  "What does chmod 755 mean?")
t("CI/CD", "intermediate", "What is CI/CD and why is it useful?",
  ["continuous integration|integration", "continuous delivery|continuous deployment|deployment", "automate|automation|automated", "test|tests|testing", "pipeline", "build"],
  "Continuous Integration automatically builds and tests code on every commit; Continuous Delivery/Deployment automatically releases it. A pipeline catches bugs early, shortens feedback loops and makes releases repeatable.",
  "What stages would you put in a basic pipeline?")
t("Unit Testing", "beginner", "What is unit testing and why is it important?",
  ["unit", "test", "isolat|isolated|small", "regression|bugs|bug", "pytest|junit|unittest", "assert|assertion", "mock"],
  "Unit tests check small pieces of code (functions/classes) in isolation using assertions. They catch regressions early, document expected behaviour and make refactoring safer. Tools include pytest, unittest and JUnit; mocks replace external dependencies.",
  "What is the difference between a unit test and an integration test?")
# ---------------------------------------------------------------- ML / data
t("Machine Learning", "beginner", "What is the difference between supervised and unsupervised learning?",
  ["labeled|labelled|labels", "supervised", "unsupervised", "classification", "regression", "clustering", "example"],
  "Supervised learning trains on labelled data to predict outcomes (classification and regression). Unsupervised learning finds structure in unlabelled data, such as clustering or dimensionality reduction.",
  "Give an example problem for each.")
t("Machine Learning", "intermediate", "What is overfitting and how can you reduce it?",
  ["overfit|overfitting", "training", "test|validation|unseen", "generalize|generalise|generalization", "regularization|regularisation|dropout", "cross-validation|cross validation", "more data|simpler"],
  "Overfitting happens when a model memorises the training data and performs poorly on unseen data. Reduce it with more data, a simpler model, regularisation, dropout, early stopping and cross-validation.",
  "How can you detect overfitting from learning curves?")
t("Machine Learning", "intermediate", "Explain precision, recall and F1-score.",
  ["precision", "recall", "f1", "true positive", "false positive", "false negative", "harmonic"],
  "Precision = TP/(TP+FP): of predicted positives, how many are correct. Recall = TP/(TP+FN): of actual positives, how many were found. F1 is the harmonic mean of the two, useful for imbalanced classes where accuracy is misleading.",
  "When would you prioritise recall over precision?")
t("NLP", "intermediate", "What is TF-IDF and how is it used?",
  ["term frequency|tf", "inverse document frequency|idf", "weight|weighting", "common words|rare", "vector", "cosine|similarity", "document"],
  "TF-IDF weights a word by how often it appears in a document (term frequency) multiplied by how rare it is across documents (inverse document frequency), so common words get low weight and distinctive words high weight. The resulting vectors can be compared with cosine similarity for search or text classification.",
  "Why is cosine similarity preferred over Euclidean distance for text?")
t("Pandas", "beginner", "How do you handle missing values in a pandas DataFrame?",
  ["isnull|isna|missing", "dropna|drop", "fillna|fill|impute|imputation", "mean|median", "dataframe", "nan"],
  "First detect them with isna().sum(). Then either drop rows/columns with dropna() or fill them with fillna() using a constant, mean/median or a more advanced imputation, depending on how much data is missing and why.",
  "When is dropping missing rows a bad idea?")
t("Data Analysis", "beginner", "What steps do you follow in exploratory data analysis?",
  ["clean|cleaning", "summary|describe|statistics", "visuali", "outlier|outliers", "distribution", "correlation|relationship", "missing"],
  "Load and inspect the data, clean missing values and duplicates, compute summary statistics, check distributions and outliers, visualise relationships and correlations, and note hypotheses to test.",
  "How would you detect outliers?")
t("Problem Solving", "intermediate", "How would you find duplicates in a list of one million numbers efficiently?",
  ["set|hash set|hashset", "dictionary|hash map|hashmap|counter", "o(n)", "sort", "space|memory", "time complexity"],
  "Iterate once while keeping a set of seen values; if a value is already in the set it is a duplicate. This is O(n) time and O(n) extra space. Alternatively sort first (O(n log n)) and compare neighbours using little extra space.",
  "What would change if memory were very limited?")
t("Problem Solving", "advanced", "How would you design a URL shortener? Describe the main components.",
  ["hash|base62|encode|encoding", "database|storage", "unique|collision", "redirect", "cache", "scale|scalab", "api"],
  "Generate a unique short code (counter encoded in base62 or a hash with collision handling), store code-to-URL mappings in a database, expose an API to create links and a redirect endpoint, add a cache for hot links and scale reads with replicas and load balancing.",
  "How would you handle analytics for click counts?")

H = []  # HR
def h(topic, diff, q, concepts, expected, follow=""):
    H.append({"topic": topic, "difficulty": diff, "text": q, "key_concepts": concepts, "expected_answer": expected,
              "follow_up": follow, "qtype": "hr"})

h("Introduction", "beginner", "Tell me about yourself.",
  ["education|studying|degree|student", "skills|technologies|technical", "project|projects", "goal|looking|interested|aspire", "role|position"],
  "Give a short structure: who you are and your education, your key skills and one or two projects, and why you want this role. Keep it to about a minute and tie it to the job.",
  "Which part of your background is most relevant to this role?")
h("Motivation", "beginner", "Why do you want to work in this role?",
  ["interest|passion|interested", "skills|strength", "learn|growth|grow", "company|team|industry", "contribute|value"],
  "Explain a genuine interest, connect your skills and projects to the role's needs, mention what you want to learn and how you can contribute.",
  "What do you know about our company?")
h("Strengths", "beginner", "What are your key strengths?",
  ["strength", "example|for example|for instance|when", "result|outcome|impact", "skill", "team"],
  "Name 2-3 strengths relevant to the job and back each with a short real example showing the result.",
  "How did you develop that strength?")
h("Weaknesses", "intermediate", "What is your biggest weakness, and what are you doing about it?",
  ["weakness", "improve|improving|working on", "example|for example", "learn|course|practice", "progress|result"],
  "Pick a genuine, non-critical weakness, show self-awareness and describe concrete steps you are taking to improve, ideally with early progress.",
  "How would you know you have improved?")
h("Career goals", "intermediate", "Where do you see yourself in five years?",
  ["goal|goals", "learn|grow|growth", "skills", "responsibility|lead|senior", "company|contribute|value"],
  "Describe realistic growth: deepening technical skills, taking on more responsibility and contributing to the organisation, in line with the role you are applying for.",
  "What would you do in your first six months to move toward that?")
h("Fit", "beginner", "Why should we hire you over other candidates?",
  ["skills|skill", "project|experience", "learn|quickly|fast", "contribute|value|add", "team"],
  "Summarise the skills and projects that match the job, show you learn quickly and explain how you will add value. Be confident without disparaging others.",
  "What unique experience do you bring?")
h("Work style", "intermediate", "How do you handle pressure and tight deadlines?",
  ["prioritize|prioritise|priority", "plan|planning|schedule", "communicate|communication", "example|for example", "calm|stay"],
  "Describe prioritising tasks, breaking work into steps, communicating early about risks and staying calm, with a real example such as a project deadline.",
  "Tell me about a time you missed a deadline.")

B = []  # behavioural
def b(topic, diff, q, follow=""):
    B.append({"topic": topic, "difficulty": diff, "text": q,
              "key_concepts": ["situation|context|when i|at that time|project", "task|goal|responsib|needed to", "action|i decided|i did|i built|i created|i organised|i organized|i talked|i started|i led",
                               "result|outcome|achieved|improved|learned|delivered|finished"],
              "expected_answer": "Use the STAR method: describe the Situation, your Task, the specific Actions YOU took, and the Result (what changed, ideally with numbers, and what you learned). Keep it to about 90 seconds and choose a real example from a project, internship or college.",
              "follow_up": follow, "qtype": "behavioral"})

b("Teamwork", "beginner", "Tell me about a time you worked in a team to complete a project. What was your role?", "What would you do differently next time?")
b("Conflict", "intermediate", "Describe a disagreement you had with a teammate and how you resolved it.", "What did you learn about working with others?")
b("Problem solving", "intermediate", "Tell me about a difficult technical problem you solved. How did you approach it?", "How did you know your solution worked?")
b("Leadership", "intermediate", "Give an example of a time you took the lead on a task or project.", "How did you keep the team motivated?")
b("Failure", "intermediate", "Tell me about a time you failed or made a mistake. What did you learn?", "How did you prevent it from happening again?")
b("Time management", "beginner", "Describe a situation where you had to manage multiple deadlines.", "How do you decide what to do first?")
b("Learning", "beginner", "Tell me about a time you had to learn a new technology quickly.", "How did you check that you understood it well enough?")
b("Initiative", "advanced", "Give an example of when you went beyond what was expected of you.", "What was the impact?")

ALL_QUESTIONS = T + H + B
TOPIC_ALIASES = {  # topic name -> skills/keywords that should select it
    "OOP": ["OOP", "Java", "C++", "C#", "Python"], "Data Structures": ["Data Structures", "C", "C++", "Java"],
    "SQL": ["SQL", "MySQL", "PostgreSQL", "Oracle", "SQLite"], "MySQL": ["MySQL", "SQL"], "MongoDB": ["MongoDB", "NoSQL"],
    "REST API": ["REST API", "Flask", "Django", "FastAPI", "Express", "Node.js", "Spring Boot"], "Security": ["REST API", "Flask", "Django"],
    "Machine Learning": ["Machine Learning", "scikit-learn", "Deep Learning", "TensorFlow", "PyTorch"], "NLP": ["NLP"],
    "Pandas": ["Pandas", "NumPy", "Data Analysis"], "Data Analysis": ["Data Analysis", "Power BI", "Tableau", "Excel"],
    "Problem Solving": ["Problem Solving", "Data Structures"], "HTML": ["HTML", "CSS", "Bootstrap"], "CSS": ["CSS", "Bootstrap", "HTML"],
    "AWS": ["AWS", "Azure", "Google Cloud"], "Docker": ["Docker", "Kubernetes"], "CI/CD": ["CI/CD"], "Unit Testing": ["Unit Testing"],
}
