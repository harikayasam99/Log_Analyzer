from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
import pandas as pd
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "supersecretkey"

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"log", "txt"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Dummy user database (replace with real DB later)
users = {}

# ------------------ Utility Function ------------------
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ------------------ Default Home Route ------------------
@app.route("/")
def home():
    if "username" in session:
        return redirect(url_for("upload"))
    return redirect(url_for("login"))


# ------------------ Authentication Routes ------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username in users:
            flash("Username already exists!", "danger")
        else:
            users[username] = password
            flash("Signup successful! Please login.", "success")
            return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if users.get(username) == password:
            session["username"] = username
            return redirect(url_for("upload"))
        else:
            flash("Invalid username or password", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("username", None)
    session.pop("logfile", None)
    flash("Logged out successfully!", "info")
    return redirect(url_for("login"))


# ------------------ Upload Route ------------------
@app.route("/upload", methods=["GET", "POST"])
def upload():
    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        if "logfile" not in request.files:
            flash("No file part", "danger")
            return redirect(request.url)

        file = request.files["logfile"]

        if file.filename == "":
            flash("No file selected", "danger")
            return redirect(request.url)

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(filepath)
            session["logfile"] = filepath
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid file type (only .log, .txt allowed)", "danger")

    return render_template("upload.html")


# ------------------ Dashboard Route ------------------
@app.route("/dashboard")
def dashboard():
    if "username" not in session or "logfile" not in session:
        return redirect(url_for("login"))

    logfile = session["logfile"]
    data = []

    with open(logfile, "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 9:
                continue

            data.append({
                "ip": parts[0],
                "timestamp": parts[3][1:],   # remove [
                "request": parts[5][1:],     # remove "
                "status": parts[8]
            })

    df = pd.DataFrame(data)

    total_requests = len(df)
    error_counts = (
        df[df["status"].astype(str).str.startswith(("4", "5"))]
        ["status"].value_counts()
        .to_dict()
    )

    top_ips = (
        df[df["status"].astype(str).str.startswith(("4", "5"))]
        ["ip"].value_counts()
        .head(5)
        .to_dict()
    )

    request_types = df["request"].value_counts().to_dict()

    return render_template(
        "dashboard.html",
        total_requests=total_requests,
        error_counts=error_counts,
        top_ips=top_ips,
        request_types=request_types
    )


# ------------------ Run Server ------------------
if __name__ == "__main__":
    app.run(debug=True)
