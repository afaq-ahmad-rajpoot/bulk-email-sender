import time
import os
import sys
from datetime import datetime

# Import project modules
import config
from recipients import get_unique_recipients, extract_company_name
from email_generator import detect_industry, generate_email
from email_sender import EmailSender

# Enable ANSI colors on Windows consoles if applicable
if os.name == 'nt':
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0007
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

def colored(text: str, color_code: str) -> str:
    """
    Wraps text with ANSI color codes if stdout is a terminal.
    """
    if sys.stdout.isatty():
        return f"\033[{color_code}m{text}\033[0m"
    return text

def success_str(text: str) -> str: return colored(f"✓ {text}", "92")  # Green
def failure_str(text: str) -> str: return colored(f"✗ {text}", "91")  # Red
def info_str(text: str) -> str: return colored(f"→ {text}", "96")     # Cyan/Blue
def warn_str(text: str) -> str: return colored(f"⚠ {text}", "93")     # Yellow

def main():
    # 1. Print Summary Header
    print(colored("=" * 60, "95"))
    print(colored("          BULK EMAIL SENDER ORCHESTRATOR          ", "95"))
    print(colored("=" * 60, "95"))
    
    # Get and validate recipient list
    recipients = get_unique_recipients()
    total_recipients = len(recipients)
    
    print(info_str(f"Total Unique Recipients: {total_recipients}"))
    
    # Check CV status
    cv_exists = False
    if config.CV_FILE_PATH:
        cv_clean_path = os.path.normpath(config.CV_FILE_PATH)
        if os.path.exists(cv_clean_path):
            cv_exists = True
            print(success_str(f"CV Resume Path: '{cv_clean_path}' (Verified, will attach)"))
        else:
            print(warn_str(f"CV Resume Path: '{cv_clean_path}' (NOT FOUND, emails will send without attachment)"))
    else:
        print(warn_str("CV Resume Path: Not configured, emails will send without attachment"))
        
    # Check AI Configuration
    if config.GEMINI_API_KEY:
        print(info_str(f"AI Generator: Google Gemini API (Model: {config.GEMINI_MODEL}) [FREE TIER]"))
    elif config.ANTHROPIC_API_KEY:
        print(info_str(f"AI Generator: Anthropic Claude API (Model: {config.ANTHROPIC_MODEL})"))
    else:
        print(warn_str("AI Generator: No API key configured. Utilizing Static Fallback Template for all emails."))
        
    print(info_str(f"Sender Email Address: {config.GMAIL_ADDRESS}"))
    print(info_str(f"Configured Sleep Delay: {config.DELAY_SECONDS} seconds"))
    print(colored("=" * 60, "95"))

    if total_recipients == 0:
        print(warn_str("No recipients found in the list. Exiting."))
        return

    # Initialize stats and lists
    successful_sends = 0
    failed_sends = []
    log_entries = []
    
    # Initialize SMTP client
    sender = EmailSender()
    
    try:
        # Pre-connect to SMTP server to check configuration before starting bulk loop
        try:
            sender.connect()
        except Exception as smtp_err:
            print(failure_str(f"Initial SMTP connection failed: {smtp_err}"))
            print(failure_str("Aborting run. Please check your GMAIL_ADDRESS and GMAIL_APP_PASSWORD configuration."))
            sys.exit(1)

        # 2. Loop through all recipients
        for idx, email in enumerate(recipients, start=1):
            progress_indicator = f"[{idx}/{total_recipients}]"
            print(info_str(f"{progress_indicator} Processing: {email}"))
            
            # Extract metadata
            company_name = extract_company_name(email)
            industry = detect_industry(email)
            print(colored(f"   Company: {company_name} | Industry: {industry}", "90"))
            
            # Step A: AI Generate Email
            try:
                subject, body, generator_used = generate_email(email, company_name, industry)
                print(colored(f"   Draft Generated via: {generator_used}", "90"))
            except Exception as gen_err:
                # This block shouldn't normally execute because generate_email catches internal API exceptions and returns fallback,
                # but if an extreme error occurs, we handle it here.
                from email_generator import FALLBACK_SUBJECT, FALLBACK_BODY
                subject, body, generator_used = FALLBACK_SUBJECT, FALLBACK_BODY, "Static Fallback (Orchestrator Catch)"
                print(warn_str(f"   Generation error for {email}: {gen_err}. Using backup template."))

            # Step B: Send Email
            status = "FAILED"
            reason = ""
            try:
                sender.send_email(email, subject, body)
                print(success_str(f"Email successfully sent to: {email}"))
                successful_sends += 1
                status = "SENT"
            except Exception as send_err:
                reason = str(send_err)
                print(failure_str(f"Failed sending to: {email}"))
                print(colored(f"   Reason: {reason}", "91"))
                failed_sends.append((email, reason))
                
            # Log this record
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_entries.append({
                "timestamp": timestamp,
                "recipient": email,
                "subject": subject,
                "status": status,
                "reason": reason,
                "generator": generator_used
            })
            
            # Sleep between sends (skip after last send)
            if idx < total_recipients:
                print(colored(f"   Sleeping for {config.DELAY_SECONDS} seconds...", "90"))
                time.sleep(config.DELAY_SECONDS)
                
    finally:
        # Safely shut down SMTP connection
        sender.close()

    # 3. Save Execution Log File (email_log.txt)
    print(colored("=" * 60, "95"))
    print(info_str("Writing execution log file: email_log.txt"))
    try:
        with open("email_log.txt", "w", encoding="utf-8") as log_file:
            log_file.write("=" * 100 + "\n")
            log_file.write(f"EMAIL SENDER RUN LOG - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            log_file.write("=" * 100 + "\n\n")
            
            log_file.write(f"SUMMARY:\n")
            log_file.write(f"- Total Recipients: {total_recipients}\n")
            log_file.write(f"- Sent Successfully: {successful_sends}\n")
            log_file.write(f"- Failed: {len(failed_sends)}\n\n")
            
            log_file.write("DETAILED RECORDS:\n")
            log_file.write(f"{'Timestamp':<20} | {'Recipient':<30} | {'Status':<8} | {'Generator':<30} | {'Subject'}\n")
            log_file.write("-" * 120 + "\n")
            
            for entry in log_entries:
                status_val = entry["status"]
                reason_suffix = f" (Error: {entry['reason']})" if entry["reason"] else ""
                log_file.write(
                    f"{entry['timestamp']:<20} | "
                    f"{entry['recipient']:<30} | "
                    f"{status_val:<8} | "
                    f"{entry['generator']:<30} | "
                    f"{entry['subject']}{reason_suffix}\n"
                )
        print(success_str("Log file successfully saved."))
    except Exception as log_err:
        print(failure_str(f"Could not save log file: {log_err}"))

    # 4. Print Summary Statistics
    print(colored("=" * 60, "95"))
    print(colored("                      RUN SUMMARY                 ", "95"))
    print(colored("=" * 60, "95"))
    print(success_str(f"Total Sent Successfully: {successful_sends}"))
    if failed_sends:
        print(failure_str(f"Total Failed: {len(failed_sends)}"))
        print(colored("\nFailed Recipients List:", "91"))
        for email, reason in failed_sends:
            print(colored(f"  - {email} (Reason: {reason})", "91"))
    else:
        print(success_str("All emails processed successfully!"))
    print(colored("=" * 60, "95"))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n" + failure_str("Script terminated by user keyboard interrupt."))
        sys.exit(0)
