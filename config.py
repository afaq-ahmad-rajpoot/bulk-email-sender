import os
import sys

# Try loading python-dotenv, fallback to manual parsing if not installed
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    def load_dotenv_fallback(dotenv_path=".env"):
        if os.path.exists(dotenv_path):
            with open(dotenv_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, val = line.split("=", 1)
                        key = key.strip()
                        val = val.strip()
                        # Strip surrounding quotes
                        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                            val = val[1:-1]
                        os.environ[key] = val
    load_dotenv_fallback()

# SMTP Credentials (Required)
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

# If required SMTP configs are missing, exit gracefully with a clear message
if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
    print("\033[91mError: GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be set in your .env file.\033[0m", file=sys.stderr)
    print("Please copy .env.example to .env and fill in the correct values.", file=sys.stderr)
    sys.exit(1)

# AI API Keys (Optional, but at least one should be present to use AI generation)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# CV File Path (Optional, default to Afaq_Ahmad_CV.pdf)
CV_FILE_PATH = os.getenv("CV_FILE_PATH", "Afaq_Ahmad_CV.pdf")

# Delay config (Optional, default to 8 seconds)
delay_raw = os.getenv("DELAY_SECONDS", "8")
try:
    DELAY_SECONDS = int(delay_raw)
    if DELAY_SECONDS < 0:
        raise ValueError()
except ValueError:
    print(f"\033[93mWarning: Invalid DELAY_SECONDS value '{delay_raw}'. Using default value of 8 seconds.\033[0m")
    DELAY_SECONDS = 8

# Model naming configuration
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
