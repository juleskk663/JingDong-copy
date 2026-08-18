"""按 seed.PRODUCT_SEED 生成商品封面图（600x600 JPG）到 backend/uploads/。

与 seed.py 的 cover_url 规则对应：商品 idx（0 起）使用 seed_p{idx % 15 + 1:02d}.jpg。
可重复执行：图片存在则跳过，--force 强制重生成。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.seed import PRODUCT_SEED  # noqa: E402

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
SIZE = 600

# 分类配色：渐变（顶色, 底色）+ 角标文字
CAT_STYLES = {
    1: ((255, 61, 61), (255, 132, 92), "热卖"),
    2: ((24, 60, 122), (52, 120, 198), "手机数码"),
    3: ((213, 88, 152), (255, 148, 187), "美妆服饰"),
    4: ((52, 73, 94), (110, 144, 174), "家用电器"),
    5: ((230, 126, 34), (255, 190, 118), "食品生鲜"),
}

FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
    "C:/Windows/Fonts/simhei.ttf",    # 黑体兜底
    "C:/Windows/Fonts/simsun.ttc",    # 宋体兜底
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    raise RuntimeError("未找到可用中文字体")


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """按像素宽度逐字换行（中文无空格分词）。"""
    lines, line = [], ""
    for ch in text:
        if font.getbbox(line + ch)[2] <= max_width:
            line += ch
        else:
            lines.append(line)
            line = ch
    if line:
        lines.append(line)
    return lines[:3]  # 最多 3 行，超出截断


def draw_product(idx: int, item: tuple) -> Path:
    title, desc, price, original, cat_idx = item
    top, bottom, badge = CAT_STYLES[cat_idx]

    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):  # 垂直渐变
        t = y / SIZE
        px_row = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(SIZE):
            px[x, y] = px_row

    d = ImageDraw.Draw(img)
    f_title = load_font(52)
    f_desc = load_font(30)
    f_price = load_font(64)
    f_badge = load_font(28)
    white = (255, 255, 255)

    # 分类角标（左上圆角条）
    badge_text = f" {badge} "
    bw = f_badge.getbbox(badge_text)[2]
    d.rounded_rectangle([28, 28, 28 + bw + 16, 28 + 46], radius=12, fill=(0, 0, 0, 1))
    d.text((36, 34), badge_text, font=f_badge, fill=white)

    # 简述（角标下方）
    d.text((32, 100), desc, font=f_desc, fill=(255, 255, 255, 230))

    # 标题（中部，最多3行）
    y = 200
    for line in wrap_text(title, f_title, SIZE - 64):
        d.text((32, y), line, font=f_title, fill=white)
        y += 68

    # 价格（底部）
    d.text((32, SIZE - 110), f"¥ {price}", font=f_price, fill=white)
    ow = f_desc.getbbox(f"¥{original}")[2]
    pw = f_price.getbbox(f"¥ {price}")[2]
    d.text((48 + pw + 16, SIZE - 76), f"¥{original}", font=f_desc, fill=(255, 255, 255, 180))
    if ow:
        d.line([48 + pw + 16, SIZE - 62, 48 + pw + 16 + ow, SIZE - 62],
               fill=(255, 255, 255, 180), width=2)

    # 右下序列号，演示时便于对照
    d.text((SIZE - 100, SIZE - 46), f"NO.{idx + 1:02d}", font=f_desc, fill=(255, 255, 255, 200))

    dest = UPLOAD_DIR / f"seed_p{idx + 1:02d}.jpg"
    img.save(dest, "JPEG", quality=88)
    return dest


def main() -> None:
    force = "--force" in sys.argv
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    total_kb = 0
    for idx, item in enumerate(PRODUCT_SEED):
        dest = UPLOAD_DIR / f"seed_p{idx + 1:02d}.jpg"
        if dest.exists() and not force:
            print(f"skip  {dest.name}")
        else:
            draw_product(idx, item)
            print(f"draw  {dest.name}")
        total_kb += dest.stat().st_size
    print(f"\n{len(PRODUCT_SEED)} images, total {total_kb / 1024:.0f} KB")


if __name__ == "__main__":
    main()
