# Personalized Bulk Job Application Email Sender

A production-grade Python utility that automates and customizes cold job application emails. It automatically extracts company names from email domains, detects the company's industry, drafts a highly-contextual email cover letter using AI, and dispatches them via Gmail SMTP with optional CV attachment.

## Key Features

1. **Dual AI Integration & Cost Optimization**:
   - Uses **Google Gemini API (Gemini 2.5 Flash)** by default via native HTTP requests as a completely free AI generation tier.
   - Falls back to **Anthropic Claude API (Claude 3.5 Sonnet)** if Claude credentials are provided and Gemini is unset.
   - Falls back to a **pre-written static template** if AI API queries fail, ensuring the script runs continuously without crashing.
2. **Dynamic Industry Alignment**: Classifies target companies into 7 distinct industries (Healthcare, Legal, Automotive, Investment/Holding, Technology, Construction/Real Estate, Agriculture) and customizes the cover letter points accordingly.
3. **SMTP Connection Reuse**: Authenticates once with Gmail SMTP (over SSL on port 465) and reuses the active connection to dispatch bulk emails, with auto-reconnection safeguards on timeout.
4. **Failsafe Design**: Captures all API and sending errors per-recipient. A failure to generate or send for one recipient does not stop execution.
5. **Real-time Console & File Logging**: Outputs colored status progress to the terminal and maintains an execution report log file (`email_log.txt`).

---

## Project Structure

```text
bulk_email_sender/
├── main.py             # Orchestrates loading configs, loops recipients, logs results
├── email_generator.py  # Detects industry, contacts AI APIs, parses response, handles fallbacks
├── email_sender.py     # Connects to Gmail SMTP SSL, formats MIME, attaches CV, handles retries
├── recipients.py       # Stores recipient email lists, deduplicates, and extracts company name
├── config.py           # Loads and validates configuration variables from `.env`
├── requirements.txt    # Lists external package dependencies (anthropic, python-dotenv)
├── .env.example        # Reference configuration file template
├── .gitignore          # Prevents committing credentials or temporary files
└── README.md           # Documentation, setup, and run instructions
```

---

## Setup Instructions

### 1. Prerequisites
Ensure you have **Python 3.8+** installed on your system.

### 2. Installation
Clone or download the project folder, open a terminal, and run:
```bash
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy the `.env.example` file to `.env`:
```bash
cp .env.example .env
```
Open `.env` in a text editor and fill in your settings:

1. **AI API Key**:
   - **Google Gemini (Free Tier)**: Visit [Google AI Studio](https://aistudio.google.com/), generate an API key, and set `GEMINI_API_KEY`.
   - **Anthropic Claude**: Visit the [Anthropic Console](https://console.anthropic.com/), generate an API key, and set `ANTHROPIC_API_KEY`.
   - *Note: If both are set, the script prefers Gemini for free usage. If neither is set, the script automatically uses the pre-written fallback template.*
2. **Gmail Configuration**:
   - Set your email in `GMAIL_ADDRESS`.
   - **Gmail App Password**: You cannot use your standard password. Turn on 2-Step Verification on your Google Account, then go to:
     `Google Account > Security > 2-Step Verification > App Passwords`. Create an app password and paste it into `GMAIL_APP_PASSWORD`.
3. **Resume Attachment (Optional)**:
   - Save your PDF resume (e.g. `Afaq_Ahmad_CV.pdf`) in the project root directory.
   - Configure the name in `CV_FILE_PATH`. If the file is not found, the script prints a warning and sends the email without it.

---

## How to Run

1. Open `recipients.py` and modify the `RAW_RECIPIENTS` list to include your target contact emails.
2. Execute the orchestrator script:
   ```bash
   python main.py
   ```
3. Monitor progress in the terminal (outputs green `✓` for success, red `✗` for failure, cyan `→` for info).
4. Review the final results saved in `email_log.txt`.
