import os
from datetime import datetime, date, timedelta
from functools import wraps
from urllib.parse import urlparse

from authlib.integrations.flask_client import OAuth
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from flask_wtf.csrf import CSRFProtect
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Length
from sqlalchemy import func

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this")
db_url = os.environ.get("DATABASE_URL", "sqlite:///control_center.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "true").lower() == "true"
db = SQLAlchemy(app)
csrf = CSRFProtect(app)

oauth = OAuth(app)
google = oauth.register(
    name="google",
    client_id=os.environ.get("GOOGLE_CLIENT_ID"),
    client_secret=os.environ.get("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)

class ContactRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="new", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class PageView(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page = db.Column(db.String(160), nullable=False, index=True)
    viewed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

class ContactForm(FlaskForm):
    name = StringField("Ismingiz", validators=[DataRequired(), Length(max=100)])
    contact = StringField("Telefon yoki Telegram", validators=[DataRequired(), Length(max=160)])
    message = TextAreaField("Xabar", validators=[DataRequired(), Length(min=3, max=3000)])

def admin_only(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        if not session.get("admin_email") or not admin_email or session["admin_email"].lower() != admin_email:
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapped

@app.before_request
def count_public_page_views():
    if request.method == "GET" and not request.path.startswith(("/admin", "/auth", "/static")):
        db.session.add(PageView(page=request.path[:160]))
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()

@app.route("/")
def home():
    form = ContactForm()
    return render_template("home.html", form=form)

@app.route("/contact", methods=["POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        db.session.add(ContactRequest(
            name=form.name.data.strip(),
            contact=form.contact.data.strip(),
            message=form.message.data.strip()
        ))
        db.session.commit()
        flash("Xabaringiz qabul qilindi. Rahmat!", "success")
    else:
        flash("Iltimos, maydonlarni to‘g‘ri to‘ldiring.", "error")
    return redirect(url_for("home") + "#contact")

@app.route("/admin")
@admin_only
def dashboard():
    now = datetime.utcnow()
    today_start = datetime.combine(date.today(), datetime.min.time())
    week_start = now - timedelta(days=7)
    total_views = PageView.query.count()
    today_views = PageView.query.filter(PageView.viewed_at >= today_start).count()
    week_views = PageView.query.filter(PageView.viewed_at >= week_start).count()
    total_requests = ContactRequest.query.count()
    new_requests = ContactRequest.query.filter_by(status="new").count()
    recent = ContactRequest.query.order_by(ContactRequest.created_at.desc()).limit(8).all()
    popular = (db.session.query(PageView.page, func.count(PageView.id).label("hits"))
               .group_by(PageView.page).order_by(func.count(PageView.id).desc()).limit(6).all())
    return render_template("admin.html", total_views=total_views, today_views=today_views,
                           week_views=week_views, total_requests=total_requests,
                           new_requests=new_requests, recent=recent, popular=popular)

@app.route("/admin/requests")
@admin_only
def requests_page():
    items = ContactRequest.query.order_by(ContactRequest.created_at.desc()).all()
    return render_template("requests.html", items=items)

@app.post("/admin/requests/<int:item_id>/status")
@admin_only
def update_status(item_id):
    item = db.session.get(ContactRequest, item_id) or abort(404)
    status = request.form.get("status")
    if status not in {"new", "read", "archived"}:
        abort(400)
    item.status = status
    db.session.commit()
    return redirect(url_for("requests_page"))

@app.post("/admin/requests/<int:item_id>/delete")
@admin_only
def delete_request(item_id):
    item = db.session.get(ContactRequest, item_id) or abort(404)
    db.session.delete(item)
    db.session.commit()
    flash("Murojaat o‘chirildi.", "success")
    return redirect(url_for("requests_page"))

@app.route("/admin/login")
def admin_login():
    return render_template("login.html")

@app.route("/auth/google")
def google_login():
    if not os.environ.get("GOOGLE_CLIENT_ID") or not os.environ.get("GOOGLE_CLIENT_SECRET"):
        flash("Google OAuth sozlamalari hali kiritilmagan.", "error")
        return redirect(url_for("admin_login"))
    callback = url_for("google_callback", _external=True)
    return google.authorize_redirect(callback)

@app.route("/auth/callback")
def google_callback():
    token = google.authorize_access_token()
    user = token.get("userinfo")
    if not user:
        user = google.userinfo()
    email = (user.get("email") or "").strip().lower()
    verified = user.get("email_verified", False)
    allowed = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    if not verified or not allowed or email != allowed:
        session.clear()
        abort(403, description="Bu Google akkauntga admin ruxsati berilmagan.")
    session.clear()
    session["admin_email"] = email
    session.permanent = True
    return redirect(url_for("dashboard"))

@app.route("/admin/logout", methods=["POST"])
@admin_only
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", code=403, message="Bu sahifaga kirish uchun ruxsatingiz yo‘q."), 403

@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("Database tables created.")

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
