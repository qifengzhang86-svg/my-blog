"""往数据库插入示例文章，用于测试。用法：python seed_posts.py"""
from app import app, db, Post
from datetime import datetime

SAMPLES = [
    {
        "title": "欢迎来到我的博客",
        "slug": "welcome",
        "content": """这是第一篇博客文章。在这里可以写下你的想法、学习笔记或任何想分享的内容。

Flask 是一个轻量级的 Python Web 框架，非常适合快速搭建个人项目。祝你在编程之路上越走越远！""",
        "created_at": datetime(2025, 2, 13),
        "is_published": 1,
    },
    {
        "title": "关于 SQLite 与 Flask",
        "slug": "sqlite-and-flask",
        "content": """SQLite 无需单独安装，非常适合个人博客、原型和小型应用。

配合 Flask-SQLAlchemy，我们可以用 ORM 操作数据库，不用手写 SQL，代码更清晰。""",
        "created_at": datetime(2025, 2, 12),
        "is_published": 1,
    },
    {
        "title": "草稿：待完成的想法",
        "slug": "draft-idea",
        "content": "这是一篇未发布的草稿，只有 is_published=0 时不会在首页显示。",
        "created_at": datetime(2025, 2, 11),
        "is_published": 0,
    },
]


def seed():
    with app.app_context():
        for data in SAMPLES:
            existing = Post.query.filter_by(slug=data["slug"]).first()
            if existing:
                print(f"已存在 slug={data['slug']}，跳过")
                continue
            post = Post(**data)
            db.session.add(post)
        db.session.commit()
        print("示例文章已插入。")


if __name__ == "__main__":
    seed()
