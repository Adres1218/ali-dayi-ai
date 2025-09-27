from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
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
    
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY, name TEXT, created_at TEXT, preferences TEXT
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, text TEXT, remind_at TEXT, completed BOOLEAN DEFAULT FALSE
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, role TEXT, message TEXT, timestamp TEXT
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, title TEXT, content TEXT, created_at TEXT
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
    if hour < 6: return "İyi geceler! 🌙"
    elif hour < 12: return "Günaydın! ☀️"
    elif hour < 18: return "İyi günler! 🌤️"
    else: return "İyi akşamlar! 🌆"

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
#  WEB ARAYÜZÜ
# ==============================
@app.get("/", response_class=HTMLResponse)
def ana_sayfa():
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Ali Dayı Yapay Zeka</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: Arial; padding: 20px; background: #f0f0f0; }
            .container { max-width: 600px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; }
            #chat { height: 300px; border: 1px solid #ccc; padding: 15px; margin: 10px 0; overflow-y: scroll; }
            input { width: 70%; padding: 10px; margin-right: 10px; }
            button { padding: 10px 20px; background: #007bff; color: white; border: none; cursor: pointer; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🤖 Ali Dayı Yapay Zeka</h1>
            <div id="chat">
                <p><b>🤖 Ali Dayı:</b> Merhaba! Mesaj yazabilirsin! 👋</p>
            </div>
            <div>
                <input type="text" id="mesaj" placeholder="Mesajınız...">
                <button onclick="gonder()">Gönder</button>
            </div>
        </div>

        <script>
            async function gonder() {
                const mesaj = document.getElementById('mesaj').value;
                if (!mesaj) return;
                
                document.getElementById('mesaj').value = '';
                document.getElementById('chat').innerHTML += '<p><b>👤 Sen:</b> ' + mesaj + '</p>';
                
                try {
                    const response = await fetch('/chat', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            user_id: 'web_user',
                            text: mesaj
                        })
                    });
                    const data = await response.json();
                    document.getElementById('chat').innerHTML += '<p><b>🤖 Ali Dayı:</b> ' + data.response + '</p>';
                } catch (error) {
                    document.getElementById('chat').innerHTML += '<p style="color:red;"><b>❌ Hata:</b> ' + error + '</p>';
                }
            }
            
            // Enter tuşu desteği
            document.getElementById('mesaj').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') gonder();
            });
        </script>
    </body>
    </html>
    """)

# ==============================
#  API ENDPOINT'LERİ
# ==============================
@app.get("/api")
def api_bilgi():
    return {
        "message": "🧠 Ali Dayı Yapay Zeka Çalışıyor!",
        "version": "5.0 - Web Arayüzü Destekli",
        "endpoints": ["/", "/chat", "/register", "/sohbet"]
    }

@app.post("/register")
def register(user: UserRegister):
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

@app.post("/chat")
def chat(msg: Message):
    user_text = msg.text.lower().strip()
    add_conversation(msg.user_id, "user", user_text)

    conn = get_db_connection()
    user = conn.execute("SELECT name FROM users WHERE id=?", (msg.user_id,)).fetchone()
    conn.close()
    
    user_name = user["name"] if user else "Arkadaş"

    if user_text == "komutlar":
        reply = "📋 Komutlar: merhaba, şaka, saat, matematik işlemleri"
    elif "saat" in user_text:
        reply = f"⏰ {datetime.now().strftime('%H:%M:%S')}"
    elif "merhaba" in user_text or "selam" in user_text:
        reply = f"{time_based_greeting()} {user_name}! 👋"
    elif user_text == "şaka":
        reply = random.choice([
            "Neden yapay zeka kahve içmez? Çünkü zaten 'bean' based! 😄",
            "Ali Dayı diyor: Akıllı telefon değil, akıllı insan lazım! 📱"
        ])
    elif any(op in user_text for op in ["+", "-", "*", "/"]):
        reply = calculate_expression(user_text)
    else:
        reply = f"{time_based_greeting()} {user_name}! Nasıl yardımcı olabilirim?"

    add_conversation(msg.user_id, "assistant", reply)
    logging.info(f"User {msg.user_id}: {user_text} -> {reply}")
    return {"response": reply}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)