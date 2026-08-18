"""存量库一次性迁移：把 seed 商品的封面从 PIL 本地图换成真实图外链。

只处理 cover_url 为空或形如 /uploads/seed_pXX.jpg 的商品（seed 体系内数据），
不触碰商家通过后台自行上传/填写的图片。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal  # noqa: E402
from app.models import Product  # noqa: E402
from app.seed import seed_cover_url  # noqa: E402


def main() -> None:
    db = SessionLocal()
    try:
        rows = db.query(Product).order_by(Product.id.asc()).all()
        changed = 0
        for i, p in enumerate(rows):
            cu = (p.cover_url or "").strip()
            if cu and not (cu.startswith("/uploads/seed_p") or cu == ""):
                print(f"skip id={p.id}（非 seed 图片，保留 {cu[:60]}）")
                continue
            new = seed_cover_url(i)
            if new != cu:
                p.cover_url = new
                changed += 1
                print(f"  id={p.id:3} {cu or '(空)':26} -> {new[:70]}")
        db.commit()
        print(f"\n完成：更新 {changed} 条，其余保留")
    finally:
        db.close()


if __name__ == "__main__":
    main()
