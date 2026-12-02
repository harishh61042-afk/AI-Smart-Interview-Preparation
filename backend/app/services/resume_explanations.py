"""Evidence snippets for explaining ATS matches without altering scoring."""


def matched_keyword_evidence(resume_text, keywords, limit=40):
    """Map matched keywords to their first extracted-text line, with no generated claims."""
    lines = (resume_text or "").splitlines()
    findings = []
    for keyword in (keywords or [])[:limit]:
        needle = str(keyword).strip()
        if not needle:
            continue
        for number, line in enumerate(lines, 1):
            if needle.casefold() in line.casefold():
                findings.append({"keyword": needle, "line_number": number, "evidence": line.strip()[:260]})
                break
    return findings
