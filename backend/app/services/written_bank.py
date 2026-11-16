"""Written-answer questions (typed or spoken) for the mock interview.

HR and behavioural questions are the main use: they have no single correct option, so the candidate answers in their own
words and the answer is evaluated for relevance, completeness and communication.

Entry fields (same shape as the older open-question bank): topic, difficulty, text, qtype, key_concepts, expected_answer,
follow_up.  key_concepts: "a|b" means either word/phrase counts as covering the concept.
"""
from .question_bank import B, H, T

_STAR = ["situation|context|when i|at that time|project", "task|goal|responsib|needed to", "action|i decided|i did|i started|i took",
         "result|outcome|improved|learned|achieved"]

EXTRA_HR = []


def _hr(topic, diff, text, concepts, expected, follow="", qtype="hr"):
    EXTRA_HR.append({"topic": topic, "difficulty": diff, "text": text, "qtype": qtype, "key_concepts": concepts,
                     "expected_answer": expected, "follow_up": follow})


_hr("Career goals", "beginner", "Where do you see yourself in five years?",
    ["goal|aim|want to|plan", "learn|grow|skills|develop", "company|role|team|contribute", "example|for example|step|certification"],
    "Describe realistic goals that connect to the role: the skills you want to build, the responsibility you hope to take on and how the company benefits along the way.",
    "What are you doing now to move towards that goal?")
_hr("Motivation", "beginner", "What motivates you to do your best work?",
    ["motivat|enjoy|excited|passion", "example|for example|when i|project", "learn|challenge|impact|team", "result|outcome|proud"],
    "Name what genuinely drives you (learning, solving problems, impact, teamwork) and back it up with a short real example.",
    "Tell me about a time when your motivation was low. What did you do?")
_hr("Company fit", "intermediate", "Why should we hire you instead of other candidates?",
    ["skills|strength|experience", "role|job|position|requirement", "example|project|result", "contribute|value|help|team"],
    "Match two or three of your strongest skills to what the role needs, give one short proof (project or result) and explain the value you would add.",
    "What would you do in your first 30 days?")
_hr("Work style", "beginner", "How do you handle pressure or tight deadlines?",
    ["prioriti|plan|schedule|organi", "communicat|inform|ask|team", "example|for example|when i|project", "calm|focus|result|deliver"],
    "Explain how you prioritise, break work into steps and communicate early, then give an example where you delivered under pressure.",
    "What do you do when you realise you will miss a deadline?")
_hr("Learning", "beginner", "How do you keep your technical skills up to date?",
    ["learn|course|tutorial|read", "practice|project|build|hands-on", "community|blog|documentation|github", "example|recently|for example"],
    "Describe a regular habit (courses, documentation, side projects, communities) and one recent thing you learned and applied.",
    "What is the last new tool or concept you learned and how did you use it?")
_hr("Feedback", "intermediate", "How do you respond to criticism or feedback on your work?",
    ["listen|understand|ask|clarify", "improve|learn|change|apply", "example|for example|when i|once", "grateful|positive|professional|not personal"],
    "Say that you listen without getting defensive, ask clarifying questions, apply the feedback and follow up, and give a short example.",
    "Tell me about feedback that changed how you work.")
_hr("Ethics", "intermediate", "What would you do if you noticed a teammate was making a serious mistake that nobody else had seen?",
    ["tell|inform|talk|speak|raise", "respect|private|politely|directly", "team|manager|lead|escalate", "fix|solve|prevent|result"],
    "Raise it respectfully and early, first with the teammate and then with the lead if needed, focusing on fixing the problem rather than blaming.",
    "What if the teammate ignores your concern?")
_hr("Salary", "intermediate", "What are your salary expectations and how did you arrive at that figure?",
    ["research|market|range|average", "experience|skills|role|responsib", "flexible|negotiat|package|growth", "learn|opportunit|value"],
    "Give a reasoned range based on market research and your skills, stay open to the overall package and show that growth matters to you.",
    "How would you react if the offer is below your range?")
_hr("Introduction", "beginner", "Introduce yourself in about one minute as you would at the start of an interview.",
    ["education|studying|degree|student|college", "skills|technologies|technical|strength", "project|experience|internship|built", "role|goal|looking|interested"],
    "Present yourself in a short structure: who you are, your education or experience, two or three key skills with a project, and why this role.",
    "Which part of your background is most relevant to this role?")
_hr("Strengths", "intermediate", "What is the one weakness you are currently working on, and what are you doing about it?",
    ["weakness|struggle|improve", "action|practice|course|plan|working on", "progress|result|better|improved", "example|for example|when i"],
    "Choose a real but non-critical weakness, explain the concrete steps you are taking, and show visible progress.",
    "How will you know you have improved?")
_hr("Questions", "beginner", "Do you have any questions for us? Name two good questions you would ask an interviewer and why.",
    ["team|role|day-to-day|expectation", "growth|learn|training|career", "culture|company|process|project", "why|because|helps|understand"],
    "Ask about the team, expectations, learning opportunities or how success is measured, and briefly say why each matters to you.",
    "")
_hr("Leadership", "intermediate", "Describe a situation where you took the lead without being asked.",
    _STAR, "Use STAR: describe the situation, what needed doing, the action you took to lead others and the result.",
    "What would you do differently next time?", qtype="behavioral")
_hr("Adaptability", "intermediate", "Tell me about a time when requirements changed suddenly in the middle of your work. How did you adapt?",
    _STAR, "Use STAR: the change, what you needed to achieve, how you re-planned and communicated, and the outcome.",
    "How did the change affect your teammates?", qtype="behavioral")
_hr("Failure", "advanced", "Describe a time you failed or made a significant mistake. What did you learn?",
    ["situation|context|when i|project", "mistake|failed|wrong|error", "action|fixed|corrected|owned|took responsib", "learned|lesson|now i|changed"],
    "Pick a real mistake, take ownership, explain how you fixed it and what you now do differently.",
    "How do you make sure it does not happen again?", qtype="behavioral")
_hr("Time management", "beginner", "Tell me about a time you had to manage several tasks at once. How did you decide what to do first?",
    _STAR, "Use STAR and name how you prioritised (deadline, impact, dependencies).",
    "Which tool or method do you use to track your work?", qtype="behavioral")

def _unique(items):
    seen, out = set(), []
    for q in items:
        if q["text"] not in seen:
            seen.add(q["text"])
            out.append(dict(q))
    return out


WRITTEN_HR = _unique(H + B + EXTRA_HR)
WRITTEN_TECH = _unique(T)
