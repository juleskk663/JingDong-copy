"""seed 商品真实主图直链（由 scripts/fetch_product_images.py 自动生成）。

来源：百度图片搜索直链（img*.baidu.com）；个别坑位可能为空，
为空时 seed_cover_url 回退 PIL 本地图 /uploads/seed_pXX.jpg。
"""

SEED_IMAGE_URLS = {
    0: "http://t14.baidu.com/it/u=4167996658,3550662082&fm=224&app=112&f=JPEG?w=500&h=500",  # ON 金标乳清蛋白粉 5磅
    1: "https://img0.baidu.com/it/u=1905232110,2177057051&fm=253&fmt=auto&app=120&f=JPEG?w=806&h=800",  # Apple iPhone 16 Pro Max
    2: "https://img1.baidu.com/it/u=1246819970,1446131194&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=667",  # SK-II 神仙水 230ml
    3: "https://img0.baidu.com/it/u=3171330162,1972192938&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=652",  # 美的 空气炸锅 5L
    4: "https://img1.baidu.com/it/u=229913812,1928202817&fm=253&fmt=auto&app=120&f=JPEG?w=500&h=500",  # 三只松鼠 坚果礼包
    5: "https://img0.baidu.com/it/u=2969813548,3651970930&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=651",  # 戴森吹风机 HD15
    6: "https://img2.baidu.com/it/u=2510527925,1241275770&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=662",  # 小米手环 9
    7: "https://img2.baidu.com/it/u=2688105761,283824490&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=2397",  # 华为 FreeBuds Pro
    8: "https://img2.baidu.com/it/u=722269357,3298236734&fm=253&fmt=auto&app=120&f=JPEG?w=800&h=1007",  # 优衣库 基础T恤
    9: "https://img0.baidu.com/it/u=2371810469,3940037827&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=500",  # 耐克 跑鞋 Revolution
    10: "https://img0.baidu.com/it/u=2232256090,2405155249&fm=253&fmt=auto&app=138&f=JPEG?w=559&h=420",  # 雀巢 咖啡礼盒
    11: "https://img0.baidu.com/it/u=2746209232,1821536725&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=652",  # 联想 ThinkPad X1
    12: "https://img0.baidu.com/it/u=257385524,2236845551&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=653",  # 海尔 洗衣机 8kg
    13: "https://img2.baidu.com/it/u=1721315768,3290667257&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=667",  # 珀莱雅 双抗精华
    14: "https://img2.baidu.com/it/u=2476103895,1949969206&fm=253&fmt=auto&app=138&f=JPEG?w=500&h=633",  # 良品铺子 零食大礼包
}
