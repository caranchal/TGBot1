import os
import datetime
import requests
from fastapi import FastAPI, Form, HTTPException
from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials
import logging

load_dotenv()

app = FastAPI()

# Логи
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Переменные с проверками
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
if not TELEGRAM_TOKEN:
    raise ValueError("TELEGRAM_TOKEN не задан!")

EXECUTOR_CHAT_ID = int(os.getenv('EXECUTOR_CHAT_ID', 0))
if not EXECUTOR_CHAT_ID:
    raise ValueError("EXECUTOR_CHAT_ID не задан!")

SPREADSHEET_ID = os.getenv('SPREADSHEET_ID')
SHEET_NAME = os.getenv('SHEET_NAME', 'Sheet1')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE', 'credentials.json')

# Google Sheets
SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
client = gspread.authorize(creds)

@app.post("/submit-application/")
async def submit_application(
    name: str = Form(...),
    phone: str = Form(...),
    comment: str = Form("")
):
    logger.info(f"Получена заявка с сайта: {name}, {phone}, {comment}")
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = [timestamp, name, phone, comment]

    # В Sheets
    try:
        sheet = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)
        sheet.append_row(row)
        logger.info("Записано в Sheets")
    except Exception as e:
        logger.error(f"Ошибка Sheets: {e}")
        raise HTTPException(500, "Ошибка сохранения в таблицу")

    # В Telegram исполнителю
    message = f"Заявка с сайта:\nИмя: {name}\nТелефон: {phone}\nКомментарий: {comment}\nВремя: {timestamp}"
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": EXECUTOR_CHAT_ID, "text": message}
    resp = requests.post(url, json=payload)
    if not resp.ok:
        logger.error(f"Ошибка TG: {resp.text}")
        raise HTTPException(500, "Ошибка отправки в TG")

    return {"status": "success", "message": "Заявка принята"}

# Для теста endpoint
@app.get("/")
def root():
    return {"message": "Backend работает"}