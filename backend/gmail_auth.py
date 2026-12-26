"""Run locally with your Google OAuth desktop credentials (credentials.json)."""
from pathlib import Path
import os
from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow
load_dotenv(Path(__file__).with_name(".env"))
flow=InstalledAppFlow.from_client_secrets_file("credentials.json",["https://www.googleapis.com/auth/gmail.send"])
creds=flow.run_local_server(port=0)
Path(os.getenv("GMAIL_TOKEN_FILE","token.json")).write_text(creds.to_json(),encoding="utf-8")
print("Gmail authorization saved locally. Never commit credentials.json or token.json.")
