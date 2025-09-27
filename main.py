from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime, timedelta
import random
import sqlite3
import logging
from typing import Optional

# ==============================
#  LOGGING
# ==============================
logging.basicConfig(
    filename="ali_dayi_ai.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# ==============================
#  FASTAPI APP
# ==============================
app = FastAPI(title="Ali Dayı Yapay Zeka", version="5.0")

# ==============================
#  DATABASE (SQLite)
# ==============================
DB_FILE = "ali_dayi_ai.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Kullanıcılar
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        name TEXT,
        created_at TEXT,
        preferences TEXT
    )""")
    
    # Hatırlatıcılar
    c.execute("""CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        text TEXT,
        remind_at TEXT,
        completed BOOLEAN DEFAULT FALSE
    )""")
    
    # Konuşma geçmişi
    c.execute("""CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        role TEXT,
        message TEXT,
        timestamp TEXT
    )""")
    
    # Notlar
    c.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        title TEXT,
        content TEXT,
        created_at TEXT
    )""")
    
    conn.commit()
    conn.close()

init_db()

# ==============================
#  MODELLER
# ==============================
class Message(BaseModel):
    user_id: str
    text: str

class ReminderRequest(BaseModel):
    user_id: str
    text: str
    minutes: int

class UserRegister(BaseModel):
    user_id: str
    name: str

class NoteCreate(BaseModel):
    user_id: str
    title: str
    content: str

# ==============================
#  YARDIMCI FONKSİYONLAR
# ==============================
def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def add_conversation(user_id: str, role: str, message: str):
    conn = get_db_connection()
    conn.execute("INSERT INTO conversations (user_id, role, message, timestamp) VALUES (?,?,?,?)",
                (user_id, role, message, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_user_conversation(user_id: str, limit: int = 10):
    conn = get_db_connection()
    rows = conn.execute("SELECT role, message FROM conversations WHERE user_id=? ORDER BY id DESC LIMIT ?", 
                       (user_id, limit)).fetchall()
    conn.close()
    return [dict(row) for row in rows[::-1]]

def time_based_greeting():
    hour = datetime.now().hour
    if hour < 6:
        return "İyi geceler! 🌙"
    elif hour < 12:
        return "Günaydın! ☀️"
    elif hour < 18:
        return "İyi günler! 🌤️"
    else:
        return "İyi akşamlar! 🌆"

def calculate_expression(expression: str):
    try:
        expression = expression.replace("x", "*").replace("×", "*").replace("÷", "/")
        allowed_chars = set("0123456789+-*/.() ")
        if all(c in allowed_chars for c in expression):
            result = eval(expression)
            return f"🧮 Sonuç: {expression} = {result}"
        else:
            return "❌ Sadece matematik işlemleri yapılabilir."
    except Exception as e:
        return f"❌ Hesaplama hatası: {str(e)}"

# ==============================
#  ENDPOINTLER
# ==============================
@app.get("/")
def home():
    return {
        "message": "🧠 Ali Dayı Yapay Zeka Çalışıyor!",
        "version": "5.0 - Profesyonel Sistem",
        "features": ["SQLite Database", "Kullanıcı Sistemi", "Hatırlatıcılar", "Not Defteri"]
    }

@app.post("/register")
def register(user: UserRegister):
    """Yeni kullanıcı kaydı"""
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO users (id, name, created_at, preferences) VALUES (?,?,?,?)",
                    (user.user_id, user.name, datetime.now().isoformat(), "{}"))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Bu kullanıcı zaten kayıtlı.")
    conn.close()
    return {"message": f"✅ Hoş geldin {user.name}! Kaydın başarılı."}

@app.post("/note")
def create_note(note: NoteCreate):
    """Yeni not oluştur"""
    conn = get_db_connection()
    conn.execute("INSERT INTO notes (user_id, title, content, created_at) VALUES (?,?,?,?)",
                (note.user_id, note.title, note.content, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return {"message": f"📝 Not kaydedildi: {note.title}"}

@app.get("/notes/{user_id}")
def get_notes(user_id: str):
    """Kullanıcının notlarını getir"""
    conn = get_db_connection()
    rows = conn.execute("SELECT title, content, created_at FROM notes WHERE user_id=?", (user_id,)).fetchall()
    conn.close()
    return {"notes": [dict(row) for row in rows]}

@app.post("/reminder")
def add_reminder(req: ReminderRequest):
    """Hatırlatıcı ekle"""
    remind_time = datetime.now() + timedelta(minutes=req.minutes)
    conn = get_db_connection()
    conn.execute("INSERT INTO reminders (user_id, text, remind_at) VALUES (?,?,?)",
                (req.user_id, req.text, remind_time.isoformat()))
    conn.commit()
    conn.close()
    return {"message": f"🔔 Hatırlatıcı: '{req.text}' ({req.minutes} dakika sonra)"}

@app.get("/reminders/{user_id}")
def get_reminders(user_id: str):
    """Kullanıcının hatırlatıcılarını getir"""
    conn = get_db_connection()
    rows = conn.execute("SELECT text, remind_at FROM reminders WHERE user_id=? AND completed=FALSE", (user_id,)).fetchall()
    conn.close()
    return {"reminders": [dict(row) for row in rows]}

@app.post("/chat")
def chat(msg: Message):
    """Ana sohbet sistemi"""
    user_text = msg.text.lower().strip()
    add_conversation(msg.user_id, "user", user_text)

    # Kullanıcı bilgilerini al
    conn = get_db_connection()
    user = conn.execute("SELECT name FROM users WHERE id=?", (msg.user_id,)).fetchone()
    conn.close()
    
    user_name = user["name"] if user else "Arkadaş"

    # Komutlar
    if user_text == "komutlar":
        reply = f"""
🧠 {user_name} için Komutlar:

📝 Notlar:
• 'not al [başlık] [içerik]' - Yeni not
• 'notlarım' - Tüm notlar

🔔 Hatırlatıcılar:
• 'hatırlat [metin] [dakika]' - Hatırlatıcı ekle
• 'hatırlatıcılarım' - Aktif hatırlatıcılar

🎮 Eğlence:
• 'zar at' - Zar at
• 'şaka' - Rastgele şaka
• 'hesapla 5+3' - Matematik

ℹ️ Bilgi:
• 'saat' - Şu anki zaman
• 'geçmiş' - Konuşma geçmişi
"""
    elif "saat" in user_text:
        reply = f"⏰ {datetime.now().strftime('%H:%M:%S')}"
    elif "merhaba" in user_text or "selam" in user_text:
        reply = f"{time_based_greeting()} {user_name}! 👋"
    elif user_text == "şaka":
        reply = random.choice([
            "Neden yapay zeka kahve içmez? Çünkü zaten 'bean' based! 😄",
            f"{user_name}, Ali Dayı diyor ki: 'Akıllı telefon değil, akıllı insan lazım!' 📱"
        ])
    elif user_text == "zar at":
        reply = f"🎲 Zar sonucu: {random.randint(1, 6)}"
    elif user_text == "geçmiş":
        history = get_user_conversation(msg.user_id)
        if history:
            reply = "📝 Son konuşmalar:\n" + "\n".join([f"{h['role']}: {h['message']}" for h in history[-5:]])
        else:
            reply = "Henüz konuşma geçmişin yok."
    elif user_text == "notlarım":
        notes = get_notes(msg.user_id)["notes"]
        if notes:
            reply = "📋 Notların:\n" + "\n".join([f"- {n['title']}: {n['content']}" for n in notes])
        else:
            reply = "Henüz notun yok. 'not al' ile not ekleyebilirsin."
    elif user_text.startswith("not al"):
        try:
            parts = user_text.split(" ", 2)
            if len(parts) >= 3:
                title, content = parts[1], parts[2]
                create_note(NoteCreate(user_id=msg.user_id, title=title, content=content))
                reply = f"📝 Not kaydedildi: {title}"
            else:
                reply = "❌ Format: not al [başlık] [içerik]"
        except Exception as e:
            reply = f"❌ Not kaydedilemedi: {str(e)}"
    elif user_text.startswith("hatırlat"):
        try:
            parts = user_text.split()
            text = " ".join(parts[1:-1])
            minutes = int(parts[-1])
            remind_time = datetime.now() + timedelta(minutes=minutes)
            conn = get_db_connection()
            conn.execute("INSERT INTO reminders (user_id, text, remind_at) VALUES (?,?,?)",
                        (msg.user_id, text, remind_time.isoformat()))
            conn.commit()
            conn.close()
            reply = f"🔔 Hatırlatıcı eklendi: '{text}' {minutes} dakika sonra."
        except:
            reply = "❌ Hatırlatıcı formatı: hatırlat [metin] [dakika]"
    elif any(op in user_text for op in ["+", "-", "*", "/"]):
        reply = calculate_expression(user_text)
    else:
        reply = f"{time_based_greeting()} {user_name}! Nasıl yardımcı olabilirim? 'komutlar' yaz."

    add_conversation(msg.user_id, "assistant", reply)
    logging.info(f"User {msg.user_id}: {user_text} -> {reply}")
    return {"response": reply}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)