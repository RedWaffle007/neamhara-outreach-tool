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
            variations[2] if len(variations) > 2 else '',
        ])
        return True
    except Exception as e:
        print(f'Sheet write failed: {e}')
        return False


def read_history(limit: int = 100) -> list[dict]:
    try:
        sheet = _get_sheet()
        rows = sheet.get_all_records()  # Uses row 1 headers as dict keys
        return list(reversed(rows))[:limit]  # Most recent first
    except Exception as e:
        print(f'Sheet read failed: {e}')
        return []
