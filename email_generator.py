import urllib.request
import urllib.error
import json
import re
import sys
import config

# Industry keywords mapping as requested
INDUSTRY_KEYWORDS = {
    "healthcare": [
        "hospital", "health", "clinic", "care", "fakeeh", 
        "mouwasat", "dallah", "jhah", "habib"
    ],
    "legal/law firm": ["law", "legal"],
    "automotive": ["motor", "auto", "car"],
    "investment & holding": ["holding", "invest", "capital"],
    "technology": ["tech", "soft", "inno", "digital"],
    "construction/real estate": [
        "construct", "archi", "build", "emaar", 
        "bonyan", "nhc", "artar"
    ],
    "agriculture": ["farm", "agri"]
}

# Pre-written static fallback template
FALLBACK_SUBJECT = "Full Stack Developer — Open to Opportunities | Afaq Ahmad"
FALLBACK_BODY = """Dear Hiring Manager,

I am Afaq Ahmad, a Full Stack Developer with 2+ years of experience building scalable web applications using React.js, Next.js, Node.js, FastAPI, PostgreSQL, and MongoDB.

I am currently working at Eprecisio Technologies LLC on a high-volume social media analytics platform. Previously at Dzone Technologies, I delivered multiple production applications including a car-selling platform, a goods management dashboard, and a scam reporting system with Stripe payments and 2FA.

I would welcome the opportunity to contribute to your team. Please find my resume attached.

Best regards,
Afaq Ahmad
Full Stack Developer
Phone: +923074102357
Email: afaq.dev.js@gmail.com
LinkedIn: https://www.linkedin.com/in/rajpoot-developer/"""

def detect_industry(email: str) -> str:
    """
    Detects the industry from the email domain using keywords.
    """
    try:
        domain = email.split("@")[1].lower()
    except IndexError:
        return "general business"
        
    for industry, keywords in INDUSTRY_KEYWORDS.items():
        if any(keyword in domain for keyword in keywords):
            return industry
            
    return "general business"

def build_prompt(company_name: str, industry: str) -> str:
    """
    Constructs the prompt for Claude / Gemini based on applicant profile and rules.
    """
    return f"""You are writing a cold job application email for Afaq Ahmad, a Full Stack Developer.

Company: {company_name}
Industry: {industry}

Rules:
- 150-180 words max
- Mention company name in opening line
- If healthcare: mention IT/software systems support for hospitals
- If legal: mention case mgmt tools, web portals for law firms
- If automotive: mention dealer mgmt systems, inventory platforms
- If construction/real estate: mention property portals, project dashboards
- If tech/general: highlight full stack skills and scalable app experience
- Always end with:
  Phone: +923074102357
  Email: afaq.dev.js@gmail.com
  LinkedIn: https://www.linkedin.com/in/rajpoot-developer/
- No emojis, no bullet checkmarks
- Professional and concise tone

Output format (strictly follow):
SUBJECT: <subject line>
BODY:
<email body>"""

def parse_ai_response(text: str) -> tuple[str, str]:
    """
    Parses the Subject and Body from AI response.
    Returns (subject, body). Returns ("", "") if parsing fails.
    """
    if not text:
        return "", ""

    # --- Pre-processing: strip markdown artifacts that Gemini often adds ---
    # Remove markdown code fences (```text ... ```, ```email ... ```, ``` ... ```)
    cleaned = re.sub(r"^```[a-zA-Z]*\s*\n?", "", text.strip())
    cleaned = re.sub(r"\n?```\s*$", "", cleaned.strip())
    # Remove bold markdown markers (**text** -> text)
    cleaned = re.sub(r"\*\*", "", cleaned)
    # Remove leading/trailing whitespace after cleanup
    cleaned = cleaned.strip()

    subject = ""
    body = ""
    
    # Try parsing by line matching first (standard expected format)
    lines = cleaned.splitlines()
    body_lines = []
    in_body = False
    
    for line in lines:
        stripped = line.strip()
        if stripped.upper().startswith("SUBJECT:"):
            subject = re.sub(r"^subject:\s*", "", stripped, flags=re.IGNORECASE).strip()
        elif stripped.upper().startswith("BODY:"):
            in_body = True
        elif in_body:
            body_lines.append(line)
            
    if subject and body_lines:
        body = "\n".join(body_lines).strip()
        return subject, body
        
    # Fallback to general splits if line-by-line didn't match perfectly
    try:
        if "SUBJECT:" in cleaned.upper() and "BODY:" in cleaned.upper():
            parts = re.split(r'BODY:', cleaned, flags=re.IGNORECASE)
            sub_part = parts[0]
            body = parts[1].strip()
            sub_match = re.search(r'SUBJECT:\s*(.*)', sub_part, re.IGNORECASE)
            if sub_match:
                subject = sub_match.group(1).strip()
            return subject, body
    except Exception:
        pass
        
    return "", ""

def call_gemini_api(prompt: str) -> str:
    """
    Calls Google Gemini API via standard HTTP POST request.
    This avoids extra libraries and enables a completely free AI generation tier.
    """
    if not config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured.")
        
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "maxOutputTokens": 400
        }
    }
    
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    with urllib.request.urlopen(req, timeout=20) as response:
        res_data = json.loads(response.read().decode("utf-8"))
        return res_data["candidates"][0]["content"]["parts"][0]["text"]

def call_claude_api(prompt: str) -> str:
    """
    Calls Anthropic Claude API using the anthropic library.
    """
    if not config.ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY is not configured.")
        
    try:
        import anthropic
    except ImportError:
        print("\033[91mError: 'anthropic' package is not installed. Please run: pip install -r requirements.txt\033[0m", file=sys.stderr)
        raise
        
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    
    message = client.messages.create(
        model=config.ANTHROPIC_MODEL,
        max_tokens=400,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    return message.content[0].text

def generate_email(email: str, company_name: str, industry: str) -> tuple[str, str, str]:
    """
    Orchestrates the AI email generation:
    1. Checks if Gemini API key is configured (preferred free tier).
    2. Otherwise, falls back to Claude API key.
    3. If any API call fails, falls back to the static template.
    Returns (subject, body, generator_used).
    """
    prompt = build_prompt(company_name, industry)
    
    # Try Gemini First
    if config.GEMINI_API_KEY:
        try:
            raw_text = call_gemini_api(prompt)
            subject, body = parse_ai_response(raw_text)
            if subject and body:
                return subject, body, f"Gemini ({config.GEMINI_MODEL})"
            else:
                print(f"\033[93mWarning: Failed to parse Gemini response for {email}. Falling back to default template.\033[0m")
        except Exception as e:
            print(f"\033[93mWarning: Gemini API call failed for {email} ({str(e)}). Trying Claude fallback...\033[0m")
            
    # Try Claude Second
    if config.ANTHROPIC_API_KEY:
        try:
            raw_text = call_claude_api(prompt)
            subject, body = parse_ai_response(raw_text)
            if subject and body:
                return subject, body, f"Claude ({config.ANTHROPIC_MODEL})"
            else:
                print(f"\033[93mWarning: Failed to parse Claude response for {email}. Falling back to default template.\033[0m")
        except Exception as e:
            print(f"\033[93mWarning: Claude API call failed for {email} ({str(e)}). Falling back to default template.\033[0m")
            
    # Fallback to static template
    return FALLBACK_SUBJECT, FALLBACK_BODY, "Static Fallback Template"
