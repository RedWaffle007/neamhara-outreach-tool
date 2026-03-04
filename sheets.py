# sheets.py — Google Sheets read/write. No UI code here.
import gspread
import streamlit as st
from google.oauth2.service_account import Credentials
from datetime import datetime

SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
]


def _get_sheet():
    creds_dict = dict(st.secrets['google_credentials'])
    creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_key(st.secrets['google']['spreadsheet_id']).sheet1


def log_to_sheet(generated_by, contact_name, company, msg_type, variations) -> bool:
    """Log initial outreach generation (connection note or follow-up)."""
    try:
        sheet = _get_sheet()
        sheet.append_row([
            datetime.now().strftime('%Y-%m-%d %H:%M'),
            generated_by,
            contact_name,
            company,
            msg_type.replace('_', ' '),
            variations[0] if len(variations) > 0 else '',
            variations[1] if len(variations) > 1 else '',
            '',  # Variation 3 slot kept for backward compat — always empty now
        ])
        return True
    except Exception as e:
        print(f'Sheet write failed: {e}')
        return False


def log_reply_to_sheet(generated_by, contact_name, company, target_msg, variations) -> bool:
    """Log a thread reply generation."""
    try:
        sheet = _get_sheet()
        sheet.append_row([
            datetime.now().strftime('%Y-%m-%d %H:%M'),
            generated_by,
            contact_name,
            company,
            'thread reply',
            variations[0] if len(variations) > 0 else '',
            variations[1] if len(variations) > 1 else '',
            '',  # reserved
        ])
        return True
    except Exception as e:
        print(f'Sheet write failed (reply): {e}')
        return False


def read_history(limit: int = 100) -> list[dict]:
    try:
        sheet = _get_sheet()
        rows = sheet.get_all_records()
        return list(reversed(rows))[:limit]
    except Exception as e:
        print(f'Sheet read failed: {e}')
        return []