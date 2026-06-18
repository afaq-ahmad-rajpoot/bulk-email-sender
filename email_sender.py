import smtplib
import os
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import config

class EmailSender:
    """
    Manages a persistent connection to the Gmail SMTP server.
    Handles message formatting and sending cold emails with attachments.
    """
    def __init__(self):
        self.server = None
        self.sender_email = config.GMAIL_ADDRESS
        self.app_password = config.GMAIL_APP_PASSWORD
        self.cv_path = config.CV_FILE_PATH

    def connect(self) -> None:
        """
        Connects and logs into the Gmail SMTP server.
        """
        # Close any existing connection first
        self.close()
        
        try:
            # Port 465 for SMTP over SSL
            self.server = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30)
            self.server.login(self.sender_email, self.app_password)
        except Exception as e:
            self.server = None
            raise ConnectionError(f"Failed to connect or log into SMTP server: {str(e)}") from e

    def is_connected(self) -> bool:
        """
        Checks if the server connection is alive.
        """
        if not self.server:
            return False
        try:
            # Use SMTP NOOP command to test if connection is still active
            status = self.server.noop()[0]
            return status == 250
        except Exception:
            return False

    def send_email(self, recipient_email: str, subject: str, body: str) -> None:
        """
        Constructs and sends a MIME multipart email.
        If the CV PDF file exists, it will be attached.
        If connection has been lost, it attempts to reconnect automatically.
        """
        # Reconnect if not currently connected
        if not self.server or not self.is_connected():
            self.connect()

        # Build MIMEMultipart message
        msg = MIMEMultipart()
        msg['From'] = self.sender_email
        msg['To'] = recipient_email
        msg['Subject'] = subject

        # Attach text body
        msg.attach(MIMEText(body, 'plain', 'utf-8'))

        # Handle attachment (optional)
        if self.cv_path:
            # Clean file path and resolve
            clean_cv_path = os.path.normpath(self.cv_path)
            if os.path.exists(clean_cv_path):
                try:
                    with open(clean_cv_path, 'rb') as f:
                        # Safely extract base filename to prevent path traversal issues in email attachment metadata
                        filename = os.path.basename(clean_cv_path)
                        attachment = MIMEApplication(f.read(), _subtype="pdf")
                        attachment.add_header(
                            'Content-Disposition',
                            'attachment',
                            filename=filename
                        )
                        msg.attach(attachment)
                except Exception as e:
                    print(f"\033[93mWarning: Could not read CV file at '{clean_cv_path}' ({str(e)}). Sending email without attachment.\033[0m")
            else:
                print(f"\033[93mWarning: CV file not found at '{clean_cv_path}'. Sending email without attachment.\033[0m")

        try:
            self.server.send_message(msg)
        except smtplib.SMTPServerDisconnected:
            # Connection was dropped; try to reconnect once and retry sending
            print("\033[93mWarning: SMTP connection lost. Reconnecting...\033[0m")
            self.connect()
            self.server.send_message(msg)
        except Exception as e:
            # Invalidate connection on other network errors
            self.close()
            raise e

    def close(self) -> None:
        """
        Safely shuts down the SMTP connection.
        """
        if self.server:
            try:
                self.server.quit()
            except Exception:
                pass
            finally:
                self.server = None
