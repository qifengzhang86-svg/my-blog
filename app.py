import os
import re
from flask import Flask, render_template, abort, redirect, url_for, request, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime


def slugify(s):
    if not s or not s.strip():
        return "post"
    s = re.sub(r"[^\w\s\-]", "", s.strip())
    s = re.sub(r"[-\s]+", "-", s).strip("-")
    return s.lower() if s else "post"


def ensure_unique_slug(slug, exclude_post_id=None):
    base = slug
    n = 1
    while True:
        q = Post.query.filter_by(slug=slug)
        if exclude_post_id is not None:
            q = q.filter(Post.id != exclude_post_id)
        if q.first() is None:
            return slug
        n += 1
        slug = f"{base}-{n}"


def meta_description_from_html(html, max_length=150):
    """从 HTML 正文生成 meta description：去标签、去换行，截取前 max_length 字。"""
    if not html:
        return ""
    text = re.sub(r"<[^>]+>", "", html)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_length:
        return text
    return text[:max_length].rstrip() + "…"


app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///blog.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
app.config["BLOG_NAME"] = os.environ.get("BLOG_NAME", "我的博客")
app.config["SITE_DESCRIPTION"] = os.environ.get("SITE_DESCRIPTION", "个人博客，记录与分享。")

db = SQLAlchemy(app)


class Post(db.Model):
    __tablename__ = "posts"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_published = db.Column(db.Integer, default=0)  # 1 表示发布

    def __repr__(self):
        return f"<Post {self.slug}>"


@app.route("/")
def index():
    posts = Post.query.filter_by(is_published=1).order_by(Post.created_at.desc()).all()
    return render_template(
        "index.html",
        posts=posts,
        blog_name=app.config["BLOG_NAME"],
        site_description=app.config["SITE_DESCRIPTION"],
    )


@app.route("/post/<slug>")
def post_detail(slug):
    post = Post.query.filter_by(slug=slug, is_published=1).first_or_404()
    meta_desc = meta_description_from_html(post.content)
    return render_template(
        "post.html",
        post=post,
        blog_name=app.config["BLOG_NAME"],
        meta_description=meta_desc,
    )


# ---------- 后台 ----------
@app.before_request
def admin_require_login():
    if not request.path.startswith("/admin"):
        return
    if request.path == "/admin/login" or request.path == "/admin/logout":
        return
    if session.get("admin_logged_in"):
        return
    return redirect(url_for("admin_login"))


@app.route("/admin")
def admin_index():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template("admin/index.html", posts=posts)


@app.route("/admin/post/new", methods=["GET", "POST"])
def admin_post_new():
    if request.method == "GET":
        return render_template("admin/post_form.html", post=None)
    title = (request.form.get("title") or "").strip()
    if not title:
        return render_template("admin/post_form.html", post=None, error="请填写标题")
    raw_slug = (request.form.get("slug") or "").strip()
    slug = ensure_unique_slug(slugify(raw_slug) if raw_slug else slugify(title))
    content = request.form.get("content") or ""
    is_published = 1 if request.form.get("is_published") else 0
    post = Post(title=title, slug=slug, content=content, is_published=is_published)
    db.session.add(post)
    db.session.commit()
    return redirect(url_for("admin_index"))


@app.route("/admin/post/<int:post_id>/edit", methods=["GET", "POST"])
def admin_post_edit(post_id):
    post = Post.query.get_or_404(post_id)
    if request.method == "GET":
        return render_template("admin/post_form.html", post=post)
    title = (request.form.get("title") or "").strip()
    if not title:
        return render_template("admin/post_form.html", post=post, error="请填写标题")
    raw_slug = (request.form.get("slug") or "").strip()
    slug = slugify(raw_slug) if raw_slug else slugify(title)
    slug = ensure_unique_slug(slug, exclude_post_id=post.id)
    post.title = title
    post.slug = slug
    post.content = request.form.get("content") or ""
    post.is_published = 1 if request.form.get("is_published") else 0
    db.session.commit()
    return redirect(url_for("admin_index"))


@app.route("/admin/post/<int:post_id>/delete", methods=["POST"])
def admin_post_delete(post_id):
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    return redirect(url_for("admin_index"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        return render_template("admin/login.html")
    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        return render_template("admin/login.html", error="未配置 ADMIN_PASSWORD")
    if request.form.get("password") != password:
        return render_template("admin/login.html", error="密码错误")
    session["admin_logged_in"] = True
    return redirect(url_for("admin_index"))


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
