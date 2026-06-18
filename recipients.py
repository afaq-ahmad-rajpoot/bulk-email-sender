import re

# Raw recipient emails list (e.g. Hr@alesayi_motors.com, contact@techinno-digital.com, jobs@fakeeh-hospital.org)
# Users can add or modify recipients in this list.
RAW_RECIPIENTS = [
    "Hr@alesayi_motors.com",
    "careers@tech-inno.com",
    "jobs@habib_hospital.com",
    "contact@legal_law.com",
    "hiring@emaar_build.com",
    "hr@dallah-health.com",
    "careers@alesayi_motors.com",  # Duplicate email to test deduplication
    "info@agri-farm.com",
    "recruitment@general_biz.co",
]

def extract_company_name(email: str) -> str:
    """
    Extracts the company name from the domain part of an email address.
    e.g., 'Hr@alesayi_motors.com' -> 'Alesayi Motors'
          'careers@tech-inno.com' -> 'Tech Inno'
    """
    # Normalize email to lowercase and strip whitespace
    email_clean = email.strip().lower()
    
    # Extract domain part
    match = re.search(r"@([^@]+)$", email_clean)
    if not match:
        return "Company"
    
    domain_part = match.group(1)
    
    # Remove top-level domain (TLD) (e.g., .com, .co.uk, .org, .net, etc.)
    # We split by dot and take the first part
    domain_name = domain_part.split(".")[0]
    
    # Replace underscores and hyphens with spaces
    words_raw = re.split(r"[-_]", domain_name)
    
    # Capitalize each word and join them
    words = [word.capitalize() for word in words_raw if word]
    
    if not words:
        return "Company"
        
    return " ".join(words)

def get_unique_recipients() -> list:
    """
    Returns a deduplicated list of lowercased and stripped email addresses.
    """
    seen = set()
    unique_emails = []
    
    for email in RAW_RECIPIENTS:
        cleaned = email.strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            unique_emails.append(cleaned)
            
    return unique_emails
