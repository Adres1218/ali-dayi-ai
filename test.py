from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Message(BaseModel):
    user_id: str
    text: str

@app.get("/")
def home():
    return {"message": "TEST - Çalışıyor!"}

@app.post("/chat")
def chat(msg: Message):
    return {"response": f"TEST: '{msg.text}' mesajını aldım!"}

@app.get("/sohbet")
def sohbet():
    return """
    <html>
    <body>
        <h1>Test Sayfası</h1>
        <input id="msg">
        <button onclick="test()">Test Et</button>
        <script>
            async function test() {
                const msg = document.getElementById('msg').value;
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({user_id: 'test', text: msg})
                });
                const data = await response.json();
                alert('Cevap: ' + data.response);
            }
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)