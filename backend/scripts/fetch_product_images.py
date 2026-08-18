"""抓取 seed 商品真实主图直链，生成 app/seed_images.py。

图源调研结论（2026-08）：
- 京东搜索页 search.jd.com 已是 React SPA，HTML 无商品数据（需执行 JS），urllib 不可用；
- 必应 images/async 返回体中 murl 字段已消失（结构变更）；
- 百度图片 acjson 接口返回 JSON，middleURL 为 img*.baidu.com 真实图直链，稳定可用。

降级链路：百度图片 → 留空（由 PIL 生成图 /uploads/seed_pXX.jpg 兜底）。
可重复执行（已验证的链接直接复用）；--check 只校验现有链接是否可访问。
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.seed import PRODUCT_SEED  # noqa: E402

OUT_FILE = Path(__file__).resolve().parent.parent / "app" / "seed_images.py"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def http_get(url: str, timeout: int = 15) -> bytes | None:
    # 注意：Accept 含 image/* 会被百度 acjson 判为爬虫（Forbid spider access），
    # 此处用浏览器 AJAX 风格；图片验证走 verify 的独立请求头。
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://image.baidu.com/",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception as e:
        print(f"    GET failed: {e}")
        return None


def from_baidu(keyword: str) -> list[str]:
    """百度图片 acjson：返回中图直链候选列表（img*.baidu.com）。

    注意返回列表中常混有 w=10 之类的极小缩略图，由调用方逐个验证尺寸后选用。
    """
    url = (
        "https://image.baidu.com/search/acjson?"
        + urllib.parse.urlencode(
            {"tn": "resultjson_com", "ipn": "rj", "word": keyword, "pn": 0, "rn": 20}
        )
    )
    data = http_get(url)
    if not data:
        print("    acjson 无响应")
        return []
    try:
        items = [i for i in json.loads(data.decode("utf-8", "ignore")).get("data", []) if i]
    except Exception as e:
        print(f"    JSON 解析失败: {e}")
        return []
    out = []
    for it in items:
        u = (it.get("middleURL") or it.get("thumbURL") or "").strip()
        if u.lower().startswith("http") and "baidu.com" in u:
            out.append(u)
    print(f"    候选 {len(out)} 条")
    return out


def verify(url: str) -> tuple[bool, str]:
    """验证图片可访问且尺寸/体积合理（过滤极小缩略图）。返回 (是否通过, 原因)。"""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status == 200:
                size = int(resp.headers.get("Content-Length") or 0)
                if size and size < 4096:
                    return False, f"过小({size}B)"
                return True, "HEAD ok"
    except Exception as e:
        head_err = str(e)[:60]
    data = http_get(url, timeout=10)  # 图床不支持 HEAD 时降级 GET 验证
    if data and len(data) > 4096:
        return True, f"GET {len(data)}B"
    return False, f"HEAD({head_err})/GET 无有效数据"


def load_existing() -> dict:
    if not OUT_FILE.exists():
        return {}
    ns: dict = {}
    exec(OUT_FILE.read_text(encoding="utf-8"), ns)  # noqa: S102 信任本仓库生成文件
    return dict(ns.get("SEED_IMAGE_URLS", {}) or {})


def main() -> None:
    import time

    check_only = "--check" in sys.argv
    existing = load_existing()

    results: dict[int, str | None] = {}
    for idx, item in enumerate(PRODUCT_SEED):
        kw = re.sub(r"\s*#\d+$", "", item[0])
        old = existing.get(idx)

        if check_only:
            ok = bool(old) and verify(old)[0]
            print(f"[{idx+1:02d}] {'OK ' if ok else 'BAD'} {old or '(空)'}")
            results[idx] = old if ok else None
            continue

        url, src = None, ""
        if old and verify(old)[0]:
            url, src = old, "cached"
        if not url:
            print(f"[{idx+1:02d}] 抓取: {kw}")
            for cand in from_baidu(kw):
                ok, why = verify(cand)
                if ok:
                    url, src = cand, "baidu"
                    break
                print(f"    弃用: {why} :: {cand[:90]}")
            time.sleep(1.2)  # 限速，避免触发风控
        results[idx] = url
        print(f"    => [{src or 'fallback'}] {url or '留空(PIL兜底)'}")

    filled = sum(1 for v in results.values() if v)
    lines = [
        '"""seed 商品真实主图直链（由 scripts/fetch_product_images.py 自动生成）。',
        "",
        "来源：百度图片搜索直链（img*.baidu.com）；个别坑位可能为空，",
        "为空时 seed_cover_url 回退 PIL 本地图 /uploads/seed_pXX.jpg。",
        '"""',
        "",
        "SEED_IMAGE_URLS = {",
    ]
    for idx in sorted(results):
        u = results[idx]
        val = json.dumps(u) if u else '""'
        lines.append(f"    {idx}: {val},  # {PRODUCT_SEED[idx][0]}")
    lines += ["}", ""]
    OUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n写入 {OUT_FILE.name}：{filled}/{len(PRODUCT_SEED)} 外链可用")


if __name__ == "__main__":
    main()
