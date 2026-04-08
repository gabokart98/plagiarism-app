from flask import Flask, request, redirect, session, render_template_string
import sqlite3, os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)
app.secret_key = "clave123"

# =========================
# BASE DE DATOS
# =========================
def init_db():
    conn = sqlite3.connect("db.db")
    c = conn.cursor()

    c.execute("CREATE TABLE IF NOT EXISTS users (user TEXT, pass TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS docs (user TEXT, texto TEXT)")

    conn.commit()
    conn.close()

init_db()

# =========================
# IA SIMILITUD
# =========================
def similitud(t1, t2_list):
    if not t2_list:
        return 0

    textos = [t1] + t2_list
    vec = TfidfVectorizer()
    tfidf = vec.fit_transform(textos)
    sims = cosine_similarity(tfidf[0:1], tfidf[1:])[0]

    return max(sims) * 100

# =========================
# LOGIN
# =========================
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form["user"]
        p = request.form["pw"]

        conn = sqlite3.connect("db.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE user=? AND pass=?", (u,p))
        data = c.fetchone()
        conn.close()

        if data:
            session["user"] = u
            return redirect("/home")
        return "Error login"

    return """
    <h2>Login</h2>
    <form method="post">
    Usuario: <input name="user"><br>
    Password: <input name="pw"><br>
    <button>Entrar</button>
    </form>
    <a href="/register">Registrarse</a>
    """

# =========================
# REGISTER
# =========================
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        u = request.form["user"]
        p = request.form["pw"]

        conn = sqlite3.connect("db.db")
        c = conn.cursor()
        c.execute("INSERT INTO users VALUES (?,?)", (u,p))
        conn.commit()
        conn.close()

        return redirect("/")

    return """
    <h2>Registro</h2>
    <form method="post">
    Usuario: <input name="user"><br>
    Password: <input name="pw"><br>
    <button>Registrar</button>
    </form>
    """

# =========================
# HOME
# =========================
@app.route("/home")
def home():
    if "user" not in session:
        return redirect("/")

    return render_template_string("""
    <h2>Bienvenido {{u}}</h2>

    <textarea id="t"></textarea><br>
    <button onclick="analizar()">Analizar</button>

    <h3 id="res"></h3>

    <script>
    function analizar(){
        fetch("/api", {
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({texto:document.getElementById("t").value})
        })
        .then(r=>r.json())
        .then(d=>{
            document.getElementById("res").innerText =
            "Similitud: " + d.similitud.toFixed(2) + "%";
        });
    }
    </script>
    """, u=session["user"])

# =========================
# API
# =========================
@app.route("/api", methods=["POST"])
def api():
    texto = request.json["texto"]

    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("SELECT texto FROM docs WHERE user=?", (session["user"],))
    docs = [x[0] for x in c.fetchall()]

    sim = similitud(texto, docs)

    c.execute("INSERT INTO docs VALUES (?,?)", (session["user"], texto))
    conn.commit()
    conn.close()

    return {"similitud": sim}

# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)