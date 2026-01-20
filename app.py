from flask import Flask, request, render_template, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import qrcode
from PIL import Image
import io, os, re, time

app = Flask(__name__)
app.secret_key = "supersecretkey"  # change this in production

# Database setup
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///qr_codes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Login manager setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Models
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class QRCode(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    link = db.Column(db.String(500), nullable=False)
    fill_color = db.Column(db.String(50), default="black")
    back_color = db.Column(db.String(50), default="white")
    box_size = db.Column(db.Integer, default=10)
    border = db.Column(db.Integer, default=4)
    logo_filename = db.Column(db.String(200), nullable=True)
    image_filename = db.Column(db.String(200), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route("/")
@login_required
def home():
    return render_template("index.html")

@app.route("/", methods=["POST"])
@login_required
def generate_qr():
    link = request.form.get("link")
    fill_color = request.form.get("fill_color", "black")
    back_color = request.form.get("back_color", "white")
    box_size = int(request.form.get("box_size", 10))
    border = int(request.form.get("border", 4))
    logo_file = request.files.get("logo")

    # Generate QR
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(link)
    qr.make(fit=True)
    img = qr.make_image(fill_color=fill_color, back_color=back_color).convert("RGB")

    if logo_file and logo_file.filename != "":
        logo = Image.open(logo_file)
        logo_size = 80
        logo = logo.resize((logo_size, logo_size))
        pos = ((img.size[0] - logo_size) // 2, (img.size[1] - logo_size) // 2)
        img.paste(logo, pos, mask=logo if logo.mode == "RGBA" else None)

    # ✅ Sanitize filename to avoid WinError 123
    safe_link = re.sub(r'[^a-zA-Z0-9_-]', '_', link)
    filename = f"qr_{current_user.id}_{safe_link}_{int(time.time())}.png"
    filepath = os.path.join("static", "qr_codes", filename)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    img.save(filepath)

    # Save to DB
    qr_entry = QRCode(
        link=link,
        fill_color=fill_color,
        back_color=back_color,
        box_size=box_size,
        border=border,
        logo_filename=logo_file.filename if logo_file else None,
        image_filename=filename,
        user_id=current_user.id
    )
    db.session.add(qr_entry)
    db.session.commit()

    return send_file(filepath, mimetype="image/png")

@app.route("/history")
@login_required
def history():
    qr_codes = QRCode.query.filter_by(user_id=current_user.id).all()
    return render_template("history.html", qr_codes=qr_codes)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("home"))
        return "Invalid credentials"
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        hashed_pw = generate_password_hash(password, method="pbkdf2:sha256")
        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)