import os
from PIL import Image, ImageFont, ImageDraw

FONT_ZH_BOLD = "C:/Windows/Fonts/msjhbd.ttc"
FONT_ZH_REG = "C:/Windows/Fonts/msjh.ttc"

def get_font(path, pt):
    return ImageFont.truetype(path, int(pt * 96 / 72))

def get_fit_font(font_path, text, target_pt, max_width, min_pt=12):
    pt = target_pt
    while pt >= min_pt:
        font = get_font(font_path, pt)
        bbox = font.getbbox(text)
        if (bbox[2] - bbox[0]) <= max_width:
            return font, pt
        pt -= 1
    return get_font(font_path, min_pt), min_pt

def wrap_text(text, font, max_width):
    lines = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        test = cur + ch
        bbox = font.getbbox(test)
        if (bbox[2] - bbox[0]) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines

def sanitize_glyphs(s):
    return (s
        .replace("➔", "→")
        .replace("⇄", "／")
        .replace("↔", "／")
        .replace("🔴 ", "● ")
        .replace("✅ ", "★ ")
        .replace("①", "1")
        .replace("②", "2")
        .replace("⑥", "6")
        .replace("⑧", "8"))

ACCENT_MAP = {
    "shinkansen": ((29, 78, 216, 255), (219, 234, 254, 255), (30, 58, 138, 255)),
    "ltd": ((124, 58, 237, 255), (237, 233, 254, 255), (76, 29, 149, 255)),
    "jr": ((4, 120, 87, 255), (209, 250, 229, 255), (6, 78, 59, 255)),
    "bus": ((217, 119, 6, 255), (254, 243, 199, 255), (146, 64, 14, 255)),
}

def draw_pill(draw, x, y, text, font, bg, fg, pad_x=12, pad_y=6, radius=8, border=None):
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    w = tw + pad_x * 2
    h = th + pad_y * 2 + 4
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=bg, outline=border, width=2 if border else 0)
    draw.text((x + pad_x - bbox[0], y + pad_y - bbox[1] + 1), text, font=font, fill=fg)
    return w, h

def draw_route_platform_card(route_data, output_path):
    width = 1000
    margin = 36
    card_w = width - margin * 2
    tip_font = get_font(FONT_ZH_REG, 14)

    tag = sanitize_glyphs(route_data["tag"])
    title = sanitize_glyphs(route_data["title"])
    legs = []
    for leg in route_data["legs"]:
        clean = dict(leg)
        for k in ("name", "badge", "dep_station", "dep_platform", "arr_station", "arr_platform", "tip"):
            if clean.get(k):
                clean[k] = sanitize_glyphs(clean[k])
        legs.append(clean)

    leg_heights = []
    wrapped_tips = []
    for leg in legs:
        tip_lines = wrap_text(leg.get("tip", ""), tip_font, card_w - 52) if leg.get("tip") else []
        wrapped_tips.append(tip_lines)
        h = 166 + (len(tip_lines) * 26 + 14 if tip_lines else 0)
        leg_heights.append(h)

    header_h = 132
    footer_h = 68
    gap = 18
    total_h = header_h + 24 + sum(leg_heights) + gap * max(0, len(leg_heights) - 1) + footer_h

    img = Image.new("RGBA", (width, total_h), (241, 245, 249, 255))
    draw = ImageDraw.Draw(img)

    # Header Banner
    draw.rectangle([0, 0, width, header_h], fill=(15, 35, 75, 255))
    tag_font = get_font(FONT_ZH_BOLD, 16)
    draw.text((margin, 20), tag, font=tag_font, fill=(253, 224, 71, 255))
    title_font, _ = get_fit_font(FONT_ZH_BOLD, title, 24, card_w, min_pt=16)
    draw.text((margin, 58), title, font=title_font, fill=(255, 255, 255, 255))

    y = header_h + 24
    time_font = get_font(FONT_ZH_BOLD, 15)
    station_label_font = get_font(FONT_ZH_BOLD, 12)

    for idx, leg in enumerate(legs):
        card_h = leg_heights[idx]
        accent, soft_bg, dark_fg = ACCENT_MAP.get(leg.get("kind", "jr"), ACCENT_MAP["jr"])

        draw.rounded_rectangle([margin, y, margin + card_w, y + card_h], radius=14, fill=(255, 255, 255, 255), outline=(203, 213, 225, 255), width=2)
        draw.rounded_rectangle([margin, y, margin + 12, y + card_h], radius=6, fill=accent)
        draw.rectangle([margin + 6, y, margin + 12, y + card_h], fill=accent)

        rx = margin + 26
        ry = y + 14
        tw, th = draw_pill(draw, rx, ry, leg["time"], time_font, soft_bg, dark_fg, pad_x=10, pad_y=4, radius=7)

        badge_text = leg.get("badge", "")
        badge_w = 0
        if badge_text:
            b_font, _ = get_fit_font(FONT_ZH_BOLD, badge_text, 13, 290, min_pt=11)
            bb = b_font.getbbox(badge_text)
            badge_w = (bb[2] - bb[0]) + 22
            if "須劃位" in badge_text or "必劃" in badge_text:
                b_bg, b_fg, b_bd = (254, 226, 226, 255), (185, 28, 28, 255), (239, 68, 68, 255)
            elif "已劃位" in badge_text or "已購" in badge_text:
                b_bg, b_fg, b_bd = (220, 252, 231, 255), (22, 101, 52, 255), (34, 197, 94, 255)
            else:
                b_bg, b_fg, b_bd = (241, 245, 249, 255), (51, 65, 85, 255), (148, 163, 184, 255)
            draw_pill(draw, margin + card_w - 16 - badge_w, ry + 1, badge_text, b_font, b_bg, b_fg, pad_x=10, pad_y=4, radius=7, border=b_bd)

        name_max_w = card_w - 26 - tw - 14 - (badge_w + 18 if badge_w else 16)
        name_font, _ = get_fit_font(FONT_ZH_BOLD, leg["name"], 17, max(200, name_max_w), min_pt=13)
        draw.text((rx + tw + 12, ry + 3), leg["name"], font=name_font, fill=(15, 23, 42, 255))

        div_y = y + 58
        draw.line([margin + 24, div_y, margin + card_w - 16, div_y], fill=(226, 232, 240, 255), width=2)

        box_y = div_y + 10
        box_h = 88
        half_w = 408
        dep_x = margin + 24
        arr_x = margin + card_w - 16 - half_w

        # Dep box
        draw.rounded_rectangle([dep_x, box_y, dep_x + half_w, box_y + box_h], radius=10, fill=(239, 246, 255, 255), outline=(147, 197, 253, 255), width=2)
        draw.text((dep_x + 12, box_y + 8), "出發・搭車月台", font=station_label_font, fill=(29, 78, 216, 255))
        dep_st_font, _ = get_fit_font(FONT_ZH_BOLD, leg["dep_station"], 18, half_w - 24, min_pt=13)
        draw.text((dep_x + 12, box_y + 27), leg["dep_station"], font=dep_st_font, fill=(15, 23, 42, 255))
        dep_pf_font, _ = get_fit_font(FONT_ZH_BOLD, leg["dep_platform"], 15, half_w - 24, min_pt=11)
        draw.text((dep_x + 12, box_y + 58), leg["dep_platform"], font=dep_pf_font, fill=(185, 28, 28, 255))

        # Vector arrow
        acx = dep_x + half_w + (arr_x - (dep_x + half_w)) // 2
        acy = box_y + box_h // 2
        draw.line([acx - 14, acy, acx + 8, acy], fill=(71, 85, 105, 255), width=5)
        draw.polygon([(acx + 15, acy), (acx + 3, acy - 10), (acx + 3, acy + 10)], fill=(71, 85, 105, 255))

        # Arr box
        draw.rounded_rectangle([arr_x, box_y, arr_x + half_w, box_y + box_h], radius=10, fill=(240, 253, 244, 255), outline=(134, 239, 172, 255), width=2)
        draw.text((arr_x + 12, box_y + 8), "抵達・下車月台", font=station_label_font, fill=(21, 128, 61, 255))
        arr_st_font, _ = get_fit_font(FONT_ZH_BOLD, leg["arr_station"], 18, half_w - 24, min_pt=13)
        draw.text((arr_x + 12, box_y + 27), leg["arr_station"], font=arr_st_font, fill=(15, 23, 42, 255))
        arr_pf_font, _ = get_fit_font(FONT_ZH_BOLD, leg["arr_platform"], 15, half_w - 24, min_pt=11)
        draw.text((arr_x + 12, box_y + 58), leg["arr_platform"], font=arr_pf_font, fill=(6, 95, 70, 255))

        tip_lines = wrapped_tips[idx]
        if tip_lines:
            ty = box_y + box_h + 10
            for tl in tip_lines:
                draw.text((margin + 26, ty), tl, font=tip_font, fill=(71, 85, 105, 255))
                ty += 26

        y += card_h + gap

    foot_font = get_font(FONT_ZH_REG, 13)
    draw.text((margin, total_h - 46), "※ 月台編號依 JR 西日本與各業者常態編排整理，當天請以車站發車看板（電光掲示板）與廣播為準。", font=foot_font, fill=(100, 116, 139, 255))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    # 轉為 8-bit 128 色調色盤並最佳化壓縮（純 UI 色塊畫質無損，檔案縮小 ~75%）
    pal = img.convert("RGB").quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    pal.save(output_path, "PNG", optimize=True)


ROUTES_DATA = [
    # --- Day 1 ---
    {
        "day": 1, "step": 1, "caption": "🚏 機場巴士月台",
        "tag": "DAY 1 ｜ 2027/01/12 (二) 15:30~16:05",
        "title": "岡山桃太郎機場 ➔ 岡山站西口（機場利木津巴士）",
        "legs": [{
            "kind": "bus", "time": "15:30~16:05", "name": "機場利木津巴士（岡電／中鐵）", "badge": "IC卡 / 現金",
            "dep_station": "岡山桃太郎機場", "dep_platform": "2 號乘車處（2番のりば）",
            "arr_station": "JR 岡山駅 西口", "arr_platform": "西口巴士總站下車",
            "tip": "出境大廳右轉走出門即達 2 號乘車處；抵岡山站西口後上 2F 步行直結 VIA INN 岡山。"
        }]
    },

    # --- Day 2 ---
    {
        "day": 2, "step": 0, "caption": "🚏 岡山➔總社月台",
        "tag": "DAY 2 ｜ 2027/01/13 (三) 07:25~07:55",
        "title": "JR 岡山駅 ➔ JR 總社駅（桃太郎線／吉備線）",
        "legs": [{
            "kind": "jr", "time": "07:25~07:55", "name": "JR 桃太郎線（吉備線）普通・総社行", "badge": "免劃位",
            "dep_station": "JR 岡山駅", "dep_platform": "10 番のりば（桃太郎線專用）",
            "arr_station": "JR 總社駅", "arr_platform": "0 番（或 2 番）のりば",
            "tip": "於 VIA INN 寄完黑貓行李後直下 10 番月台；出總社站即為計程車排班處往鬼之城。"
        }]
    },
    {
        "day": 2, "step": 3, "caption": "🚏 總社➔岡山月台",
        "tag": "DAY 2 ｜ 2027/01/13 (三) 11:04~11:33",
        "title": "JR 總社駅 ➔ JR 岡山駅（JR 伯備線／備案桃太郎線）",
        "legs": [{
            "kind": "jr", "time": "11:04~11:33", "name": "JR 伯備線 普通・岡山行（備案 11:13 桃太郎線）", "badge": "免劃位 ¥420",
            "dep_station": "JR 總社駅", "dep_platform": "2 番のりば（伯備線岡山方向）",
            "arr_station": "JR 岡山駅", "arr_platform": "3 番のりば（時刻表標示）",
            "tip": "若改搭 11:13 桃太郎線則於總社 0 番のりば發車 ➔ 岡山 10 番のりば著。"
        }]
    },
    {
        "day": 2, "step": 5, "caption": "🚏 岡山➔津山月台",
        "tag": "DAY 2 ｜ 2027/01/13 (三) 13:05~14:14",
        "title": "JR 岡山駅 ➔ JR 津山駅（JR 津山線 快速ことぶき）",
        "legs": [{
            "kind": "jr", "time": "13:05~14:14", "name": "JR 津山線 快速ことぶき・津山行", "badge": "免劃位 ¥1,170",
            "dep_station": "JR 岡山駅", "dep_platform": "9 番のりば（津山線專用）",
            "arr_station": "JR 津山駅", "arr_platform": "4 番（或 3 番）のりば",
            "tip": "備案 14:06 普通車、15:08 快速ことぶき均於岡山站 9 番のりば發車。"
        }]
    },
    {
        "day": 2, "step": 6, "caption": "🚏 津山城公車月台",
        "tag": "DAY 2 ｜ 2027/01/13 (三) 14:15~14:30",
        "title": "津山駅前 ➔ 津山城（鶴山公園・ごんごバス）",
        "legs": [{
            "kind": "bus", "time": "14:15~14:30", "name": "津山市內循環公車 ごんごバス", "badge": "¥200 / 步行10分",
            "dep_station": "JR 津山駅前 巴士中心", "dep_platform": "站前北口巴士乘車處（ごんごバス）",
            "arr_station": "鶴山公園（津山城）", "arr_platform": "津山觀光中心前下車",
            "tip": "距離僅約 800 公尺，若班次剛好沒銜接，出站直走步行約 10 分鐘即達津山城入口。"
        }]
    },
    {
        "day": 2, "step": 8, "caption": "🚏 津山➔鳥取月台",
        "tag": "DAY 2 ｜ 2027/01/13 (三) 16:38~19:07",
        "title": "津山駅 ➔ 智頭駅 ➔ 鳥取駅（JR 因美線＋智頭急行）",
        "legs": [
            {
                "kind": "jr", "time": "16:38~17:50", "name": "JR 因美線 普通（当駅始発・智頭行）", "badge": "免劃位",
                "dep_station": "JR 津山駅", "dep_platform": "1 番のりば（因美線智頭方向）",
                "arr_station": "智頭駅", "arr_platform": "JR 1～3 番のりば",
                "tip": "智頭轉乘時間 28 分鐘，留意換乘智頭急行往鳥取普通車。"
            },
            {
                "kind": "jr", "time": "18:18~19:07", "name": "智頭急行 普通・鳥取行", "badge": "免劃位 ¥1,520",
                "dep_station": "智頭駅", "dep_platform": "JR 1・2 番（或智頭線月台）",
                "arr_station": "JR 鳥取駅", "arr_platform": "1～4 番のりば（出南口）",
                "tip": "抵達鳥取站後走南口步行 2 分鐘即達 APA 飯店。"
            }
        ]
    },

    # --- Day 3 ---
    {
        "day": 3, "step": 6, "caption": "🚏 鳥取➔城崎月台",
        "tag": "DAY 3 ｜ 2027/01/14 (四) 13:33~15:28",
        "title": "鳥取駅 ➔ 濱坂駅 ➔ 城崎溫泉駅（JR 山陰本線普通）",
        "legs": [
            {
                "kind": "jr", "time": "13:33~14:19", "name": "JR 山陰本線 普通・濱坂行", "badge": "Pass免費・免劃位",
                "dep_station": "JR 鳥取駅", "dep_platform": "1～4 番のりば（依當日看板）",
                "arr_station": "JR 濱坂駅", "arr_platform": "1～3 番のりば（境界站）",
                "tip": "濱坂站為運轉境界站（1番站舍側、2・3番島式地下道連通），轉乘 19 分鐘充裕。"
            },
            {
                "kind": "jr", "time": "14:38~15:28", "name": "JR 山陰本線 普通・城崎溫泉／豐岡行", "badge": "Pass免費・免劃位",
                "dep_station": "JR 濱坂駅", "dep_platform": "同站轉乘（依現場廣播／看板）",
                "arr_station": "JR 城崎溫泉駅", "arr_platform": "1～4 番のりば（單一改札）",
                "tip": "持 JR 山陽&山陰 7 日 Pass 全程免費自由入座。"
            }
        ]
    },

    # --- Day 4 ---
    {
        "day": 4, "step": 0, "caption": "🚏 城崎➔天橋立月台",
        "tag": "DAY 4 ｜ 2027/01/15 (五) 07:13~08:45",
        "title": "城崎溫泉 ➔ 豐岡 ➔ 天橋立（特急はまかぜ2號＋丹鐵）",
        "legs": [
            {
                "kind": "ltd", "time": "07:13~07:22", "name": "JR 特急はまかぜ 2 號（大阪行）", "badge": "🔴 全車指定席・須劃位",
                "dep_station": "JR 城崎溫泉駅", "dep_platform": "4 番のりば（有電梯直達）",
                "arr_station": "JR 豐岡駅", "arr_platform": "JR 1 番のりば（少數停 4 番）",
                "tip": "豐岡若停 JR 1 番＝同月台免爬樓梯！往末端走 1~2 分過 JR／丹鐵連絡改札即達丹鐵 1 番。"
            },
            {
                "kind": "jr", "time": "07:29~08:45", "name": "京都丹後鐵道 宮豐線（当駅始発・西舞鶴行）", "badge": "Pass免費・免劃位",
                "dep_station": "豐岡駅（丹鐵）", "dep_platform": "丹鐵 1 番のりば（JR 1 番末端）",
                "arr_station": "天橋立駅", "arr_platform": "3 番（或 1・2 番）のりば",
                "tip": "備案 07:06 普通車 07:19 抵豐岡；出天橋立站右轉步行 5 分至天橋立棧橋搭 09:00 船。"
            }
        ]
    },
    {
        "day": 4, "step": 6, "caption": "🚏 籠神社➔伊根巴士",
        "tag": "DAY 4 ｜ 2027/01/15 (五) 11:24~11:50",
        "title": "神社前（籠神社前）➔ 伊根灣日出站（丹海巴士）",
        "legs": [{
            "kind": "bus", "time": "11:24~11:50", "name": "丹海路線巴士（伊根線／蒲入線・往伊根方向）", "badge": "✅ KKday電子票",
            "dep_station": "神社前（元伊勢籠神社前）", "dep_platform": "籠神社正門前站牌（往伊根側）",
            "arr_station": "伊根湾めぐり・日出", "arr_platform": "日出棧橋前下車",
            "tip": "下車即為伊根灣遊覽船日出棧橋（銜接 12:00 開航）；下車時出示 KKday 動態電子票。"
        }]
    },
    {
        "day": 4, "step": 9, "caption": "🚏 伊根➔天橋立巴士",
        "tag": "DAY 4 ｜ 2027/01/15 (五) 13:09~14:02",
        "title": "伊根灣日出站 ➔ 天橋立駅（丹海巴士回程）",
        "legs": [{
            "kind": "bus", "time": "13:09~14:02", "name": "丹海路線巴士（往天橋立駅／宮津方向）", "badge": "✅ KKday電子票",
            "dep_station": "伊根湾めぐり・日出", "dep_platform": "日出站牌（往天橋立方向側）",
            "arr_station": "天橋立駅", "arr_platform": "天橋立站前巴士站下車",
            "tip": "14:02 抵天橋立站，步行至はしだて茶屋午餐，準備搭 15:21 丹鐵往豐岡／米子。"
        }]
    },
    {
        "day": 4, "step": 11, "caption": "🚏 天橋立➔米子月台",
        "tag": "DAY 4 ｜ 2027/01/15 (五) 15:21~21:54",
        "title": "天橋立 ➔ 豐岡 ➔ 濱坂 ➔ 鳥取 ➔ 米子（轉乘月台）",
        "legs": [
            {
                "kind": "jr", "time": "15:21~16:36", "name": "京都丹後鐵道 宮豐線（豐岡行）", "badge": "Pass免費・免劃位",
                "dep_station": "天橋立駅", "dep_platform": "1・2 番のりば（過天橋下り側）",
                "arr_station": "豐岡駅（丹鐵）", "arr_platform": "丹鐵 1 番のりば",
                "tip": "豐岡轉乘空檔 53 分鐘，可從 2F 直通 AITY 超市 1F 買晚餐便當飲料。"
            },
            {
                "kind": "jr", "time": "17:29~20:02", "name": "JR 山陰本線 普通（豐岡➔濱坂 18:36/19:07➔鳥取）", "badge": "Pass免費・免劃位",
                "dep_station": "JR 豐岡駅", "dep_platform": "3・4 番のりば（城崎・濱坂方向）",
                "arr_station": "JR 鳥取駅", "arr_platform": "1～4 番のりば（轉乘 48 分）",
                "tip": "濱坂站轉乘時間 31 分鐘，依現場發車標換車往鳥取。"
            },
            {
                "kind": "ltd", "time": "20:50~21:54", "name": "JR 特急スーパーまつかぜ 13 號（米子行）", "badge": "✅ 已劃位：1號車 13A・13B",
                "dep_station": "JR 鳥取駅", "dep_platform": "3 番のりば（山陰下り特急主力）",
                "arr_station": "JR 米子駅", "arr_platform": "2～5 番のりば（2F 跨站改札）",
                "tip": "僅 2 節車廂（1號車指定席），出米子站步行 1 分鐘即達飯店。"
            }
        ]
    },

    # --- Day 5 ---
    {
        "day": 5, "step": 0, "caption": "🚏 米子➔安來月台",
        "tag": "DAY 5 ｜ 2027/01/16 (六) 07:45~08:36",
        "title": "JR 米子駅 ➔ JR 安來駅（JR 山陰本線）",
        "legs": [{
            "kind": "jr", "time": "08:28~08:36", "name": "JR 山陰本線 普通（另可搭 07:45 / 08:10）", "badge": "Pass免費・免劃位",
            "dep_station": "JR 米子駅", "dep_platform": "2・3 番（或 4・5 番）のりば",
            "arr_station": "JR 安來駅", "arr_platform": "3 番（或 2 番）のりば",
            "tip": "出安來站前即為安來市營黃色巴士站牌（接 09:12 廣瀨線往月山入口）。"
        }]
    },
    {
        "day": 5, "step": 1, "caption": "🚏 安來➔月山公車",
        "tag": "DAY 5 ｜ 2027/01/16 (六) 09:12~09:38",
        "title": "安來駅前 ➔ 月山富田城（安來市營黃色巴士）",
        "legs": [{
            "kind": "bus", "time": "09:12~09:38", "name": "安來市營黃色巴士（廣瀨線）", "badge": "現金 ¥200",
            "dep_station": "JR 安來駅前", "dep_platform": "安來站前「イエローバス」站牌",
            "arr_station": "市立病院前（月山入口）", "arr_platform": "市立病院前下車",
            "tip": "下車即為月山富田城山麓入口；注意回程 11:20 同一站牌搭車往足立美術館。"
        }]
    },
    {
        "day": 5, "step": 3, "caption": "🚏 月山➔足立公車",
        "tag": "DAY 5 ｜ 2027/01/16 (六) 11:20~11:35",
        "title": "月山富田城 ➔ 足立美術館（安來市營黃色巴士）",
        "legs": [{
            "kind": "bus", "time": "11:20~11:29", "name": "安來市營黃色巴士（往鷺之湯／足立美術館）", "badge": "現金 ¥200",
            "dep_station": "市立病院前（月山入口）", "dep_platform": "市立病院前站牌（往足立方向）",
            "arr_station": "足立美術館（鷺之湯溫泉）", "arr_platform": "足立美術館前下車",
            "tip": "入館時順手於售票處前方桌子領取 12:55（或 13:30）免費回程接駁車整理券！"
        }]
    },
    {
        "day": 5, "step": 6, "caption": "🚏 安來➔松江月台",
        "tag": "DAY 5 ｜ 2027/01/16 (六) 13:34~13:48",
        "title": "JR 安來駅 ➔ JR 松江駅（特急やくも 9 號）",
        "legs": [{
            "kind": "ltd", "time": "13:34~13:48", "name": "JR 特急やくも 9 號（出雲市行）", "badge": "✅ 已劃位：2號車 15C・15D",
            "dep_station": "JR 安來駅", "dep_platform": "3 番のりば（過天橋下り月台）",
            "arr_station": "JR 松江駅", "arr_platform": "1・2 番のりば（下り側）",
            "tip": "出松江站北口往「7 號乘車處」接 14:00 レイクライン觀光巴士往松江城。"
        }]
    },
    {
        "day": 5, "step": 7, "caption": "🚏 松江城公車月台",
        "tag": "DAY 5 ｜ 2027/01/16 (六) 14:00~14:13",
        "title": "JR 松江駅 ➔ 松江城大手前（レイクライン觀光巴士）",
        "legs": [{
            "kind": "bus", "time": "14:00~14:13", "name": "ぐるっと松江レイクライン觀光循環巴士", "badge": "¥210 / IC卡",
            "dep_station": "JR 松江駅 北口", "dep_platform": "北口 7 號乘車處（7番のりば）",
            "arr_station": "松江城（大手前）", "arr_platform": "松江城大手前下車",
            "tip": "回程 15:40~16:18 於大手前站牌搭巴士返回松江站，接 16:46 特急往米子。"
        }]
    },
    {
        "day": 5, "step": 9, "caption": "🚏 松江➔米子月台",
        "tag": "DAY 5 ｜ 2027/01/16 (六) 16:46~17:11",
        "title": "JR 松江駅 ➔ JR 米子駅（特急スーパーおき 4 號）",
        "legs": [{
            "kind": "ltd", "time": "16:46~17:11", "name": "JR 特急スーパーおき 4 號（鳥取行）", "badge": "Pass免費・自由席",
            "dep_station": "JR 松江駅", "dep_platform": "2 番のりば（米子・鳥取方向）",
            "arr_station": "JR 米子駅", "arr_platform": "1～3 番のりば（上り側）",
            "tip": "17:11 抵米子站後先步行 1 分回 Hotel Harvest In Yonago 領行李，再至北口 3 號站牌搭 17:33 日之丸巴士。"
        }]
    },
    {
        "day": 5, "step": 10, "caption": "🚏 米子➔皆生巴士",
        "tag": "DAY 5 ｜ 2027/01/16 (六) 17:33~17:52",
        "title": "JR 米子駅前 ➔ 皆生溫泉（日之丸巴士皆生線）",
        "legs": [{
            "kind": "bus", "time": "17:33~17:52", "name": "日之丸巴士 皆生線（往皆生溫泉）", "badge": "現金 / IC卡",
            "dep_station": "JR 米子駅前", "dep_platform": "3 號乘車處（3番のりば）",
            "arr_station": "皆生溫泉觀光中心", "arr_platform": "皆生温泉観光センター下車",
            "tip": "17:11 抵站先回 Hotel Harvest In Yonago 領行李（步行1分），再至北口 3 號站牌搭 17:33 發車班次。"
        }]
    },

    # --- Day 6 ---
    {
        "day": 6, "step": 0, "caption": "🚏 皆生➔米子巴士",
        "tag": "DAY 6 ｜ 2027/01/17 (日) 09:42~10:01",
        "title": "皆生溫泉 ➔ JR 米子駅（日之丸巴士皆生線）",
        "legs": [{
            "kind": "bus", "time": "09:42~10:01", "name": "日之丸巴士 皆生線（往米子駅）", "badge": "現金 / IC卡",
            "dep_station": "皆生溫泉觀光中心前", "dep_platform": "皆生温泉観光センター（往米子側）",
            "arr_station": "JR 米子駅前", "arr_platform": "米子站前巴士總站下車",
            "tip": "10:01 抵米子站，從容進站準備搭乘 10:25 特急やくも 3 號往出雲市。"
        }]
    },
    {
        "day": 6, "step": 1, "caption": "🚏 米子➔出雲月台",
        "tag": "DAY 6 ｜ 2027/01/17 (日) 10:25~11:12",
        "title": "JR 米子駅 ➔ JR 出雲市駅（特急やくも 3 號）",
        "legs": [{
            "kind": "ltd", "time": "10:25~11:12", "name": "JR 特急やくも 3 號（出雲市行）", "badge": "✅ 已劃位：4號車 2A・2B",
            "dep_station": "JR 米子駅", "dep_platform": "2・3 番（或 4・5 番）のりば",
            "arr_station": "JR 出雲市駅", "arr_platform": "2 番（或 1 番）のりば",
            "tip": "抵出雲市後出北口往「1 號公車乘車處」搭 11:40 一畑巴士往出雲大社正門。"
        }]
    },
    {
        "day": 6, "step": 2, "caption": "🚏 出雲➔大社巴士",
        "tag": "DAY 6 ｜ 2027/01/17 (日) 11:40~12:17",
        "title": "JR 出雲市駅前 ➔ 出雲大社正門（一畑巴士）",
        "legs": [{
            "kind": "bus", "time": "11:40~12:17", "name": "一畑巴士 大社・日御碕線（直達正門）", "badge": "¥510 / IC卡",
            "dep_station": "JR 出雲市駅前", "dep_platform": "北口 1 號乘車處（1番のりば）",
            "arr_station": "正門前（出雲大社）", "arr_platform": "出雲大社正門前下車",
            "tip": "請認明停靠「正門前」班次（大社・日御碕線），下車就是出雲大社勢溜大鳥居。"
        }]
    },
    {
        "day": 6, "step": 5, "caption": "🚏 大社➔出雲巴士",
        "tag": "DAY 6 ｜ 2027/01/17 (日) 15:00~15:36",
        "title": "出雲大社正門 ➔ JR 出雲市駅（一畑巴士回程）",
        "legs": [{
            "kind": "bus", "time": "15:00~15:36", "name": "一畑巴士（往 JR 出雲市駅）", "badge": "¥510 / IC卡",
            "dep_station": "出雲大社 正門前", "dep_platform": "正門前站牌（回出雲市方向）",
            "arr_station": "JR 出雲市駅前", "arr_platform": "出雲市站北口下車",
            "tip": "15:36 抵站後有 12 分鐘進站，直接上 3 番のりば搭 15:48 特急往益田。"
        }]
    },
    {
        "day": 6, "step": 6, "caption": "🚏 出雲➔益田月台",
        "tag": "DAY 6 ｜ 2027/01/17 (日) 15:48~17:36",
        "title": "JR 出雲市駅 ➔ JR 益田駅（特急スーパーおき 5 號）",
        "legs": [{
            "kind": "ltd", "time": "15:48~17:36", "name": "JR 特急スーパーおき 5 號（新山口行）", "badge": "✅ 已劃位：1號車 12C・12D",
            "dep_station": "JR 出雲市駅", "dep_platform": "3 番のりば（下り益田方向）",
            "arr_station": "JR 益田駅", "arr_platform": "1 番のりば（站舍側主力）",
            "tip": "全程直達免換車；僅 2 節車廂（1 號車為指定席）。"
        }]
    },

    # --- Day 7 ---
    {
        "day": 7, "step": 0, "caption": "🚏 益田➔津和野月台",
        "tag": "DAY 7 ｜ 2027/01/18 (一) 07:34~08:14",
        "title": "JR 益田駅 ➔ JR 津和野駅（JR 山口線普通）",
        "legs": [{
            "kind": "jr", "time": "07:34~08:14", "name": "JR 山口線 普通・新山口行", "badge": "Pass免費・免劃位",
            "dep_station": "JR 益田駅", "dep_platform": "1～3 番のりば（山口線主力 1・2 番）",
            "arr_station": "JR 津和野駅", "arr_platform": "1・2 番のりば（下り新山口方向）",
            "tip": "出站有置物櫃與觀光案內所，亦可將大件行李寄放於益田飯店，下午轉乘時順取。"
        }]
    },
    {
        "day": 7, "step": 3, "caption": "🚏 津和野➔東萩月台",
        "tag": "DAY 7 ｜ 2027/01/18 (一) 12:29~14:39",
        "title": "津和野駅 ➔ 益田駅 ➔ 東萩駅（山口線＋山陰本線）",
        "legs": [
            {
                "kind": "jr", "time": "12:29~13:10", "name": "JR 山口線 普通・益田行", "badge": "Pass免費・免劃位",
                "dep_station": "JR 津和野駅", "dep_platform": "3 番（或 2 番）のりば（益田方向）",
                "arr_station": "JR 益田駅", "arr_platform": "1～3 番のりば（轉乘 17 分）",
                "tip": "益田站 17 分鐘空檔可取回寄放於站前飯店之行李。"
            },
            {
                "kind": "jr", "time": "13:27~14:39", "name": "JR 山陰本線 普通（当駅始発・長門市行）", "badge": "Pass免費・免劃位",
                "dep_station": "JR 益田駅", "dep_platform": "2・3 番（或 1 番）のりば",
                "arr_station": "JR 東萩駅", "arr_platform": "1 番（或 2 番）のりば",
                "tip": "14:39 抵東萩站後出站直奔站前「2 號乘車處」接 14:42 まぁーるバス西回線。"
            }
        ]
    },
    {
        "day": 7, "step": 4, "caption": "🚏 東萩➔萩城巴士",
        "tag": "DAY 7 ｜ 2027/01/18 (一) 14:42~14:53",
        "title": "東萩駅前 ➔ 萩城跡指月公園（まぁーるバス西回）",
        "legs": [{
            "kind": "bus", "time": "14:42~14:53", "name": "萩循環巴士 まぁーるバス（西回・晉作くん）", "badge": "¥100 / IC卡",
            "dep_station": "JR 東萩駅前", "dep_platform": "2 號乘車處（②番のりば）",
            "arr_station": "萩城跡・指月公園入口", "arr_platform": "萩城跡入口下車",
            "tip": "若未趕上 14:42，改步行去飯店放行李後於「萩巴士中心」搭 15:20 ➔ 15:38。"
        }]
    },
    {
        "day": 7, "step": 6, "caption": "🚏 萩城➔高大巴士",
        "tag": "DAY 7 ｜ 2027/01/18 (一) 16:23~16:38",
        "title": "萩城跡 ➔ 萩巴士中心／高大（まぁーるバス西回）",
        "legs": [{
            "kind": "bus", "time": "16:23~16:38", "name": "萩循環巴士 まぁーるバス（西回・晉作くん）", "badge": "¥100 / IC卡",
            "dep_station": "萩城跡・指月公園入口", "dep_platform": "萩城跡入口站牌（西回循環線）",
            "arr_station": "萩バスセンター（萩巴士中心）", "arr_platform": "萩巴士中心下車（對面即高大）",
            "tip": "下車過馬路對面即達「萩の御厨 高大」割烹餐廳。"
        }]
    },

    # --- Day 8 ---
    {
        "day": 8, "step": 0, "caption": "🚏 東萩➔長門古市",
        "tag": "DAY 8 ｜ 2027/01/19 (二) 07:55~09:57",
        "title": "東萩駅 ➔ 長門市駅 ➔ 長門古市駅（JR 山陰本線）",
        "legs": [
            {
                "kind": "jr", "time": "07:55~08:33", "name": "JR 山陰本線 普通・長門市行", "badge": "Pass免費・免劃位",
                "dep_station": "JR 東萩駅", "dep_platform": "1 番のりば（下り長門市方向）",
                "arr_station": "JR 長門市駅", "arr_platform": "1～3 番のりば（轉乘 72 分）",
                "tip": "長門市站 2 面 3 線以跨站天橋連通，轉乘時間充裕可站內稍事休息。"
            },
            {
                "kind": "jr", "time": "09:45~09:57", "name": "JR 山陰本線 普通・小串行", "badge": "Pass免費・免劃位",
                "dep_station": "JR 長門市駅", "dep_platform": "2・3 番のりば（小串・下關方向）",
                "arr_station": "JR 長門古市駅", "arr_platform": "2 面 2 線（跨天橋出站舍）",
                "tip": "出站即搭計程車前往元乃隅神社，並約 11:35 回程銜接 12:09 列車。"
            }
        ]
    },
    {
        "day": 8, "step": 4, "caption": "🚏 古市➔防府月台",
        "tag": "DAY 8 ｜ 2027/01/19 (二) 12:09~15:11",
        "title": "長門古市 ➔ 小串 ➔ 幡生 ➔ 新下關 ➔ 新山口 ➔ 防府",
        "legs": [
            {
                "kind": "jr", "time": "12:09~14:08", "name": "JR 山陰＋山陽本線 普通（長門古市➔小串➔幡生➔新下關）", "badge": "Pass免費・免劃位",
                "dep_station": "長門古市➔小串➔幡生", "dep_platform": "小串 1~3 番 ／ 幡生 4 番のりば",
                "arr_station": "JR 新下關駅（在來線）", "arr_platform": "在來線 4 番のりば著",
                "tip": "小串轉乘僅 3 分鐘（13:16→13:19）；新下關轉新幹線 9 分鐘（4番著 ➔ 新幹線 3 番發）。"
            },
            {
                "kind": "shinkansen", "time": "14:17~14:39", "name": "JR 山陽新幹線 こだま 956 號（新大阪行）", "badge": "✅ 已劃位：4號車 19C・19D",
                "dep_station": "JR 新下關駅（新幹線）", "dep_platform": "新幹線 3 番のりば（上り）",
                "arr_station": "JR 新山口駅（新幹線）", "arr_platform": "新幹線 11 番のりば著",
                "tip": "14:39 抵新山口有 16 分鐘空檔，可快速寄放行李再下在來線 4 番月台。"
            },
            {
                "kind": "jr", "time": "14:55~15:11", "name": "JR 山陽本線 普通・岩國行", "badge": "Pass免費・免劃位",
                "dep_station": "JR 新山口駅（在來線）", "dep_platform": "在來線 4 番のりば",
                "arr_station": "JR 防府駅", "arr_platform": "1 番のりば（上り德山・廣島側）",
                "tip": "15:11 抵防府站後步行約 15~20 分鐘至防府天滿宮。"
            }
        ]
    },
    {
        "day": 8, "step": 6, "caption": "🚏 防府➔新山口月台",
        "tag": "DAY 8 ｜ 2027/01/19 (二) 16:55~17:35",
        "title": "防府天滿宮 ➔ 防府駅 ➔ 新山口駅（防長巴士＋JR）",
        "legs": [
            {
                "kind": "bus", "time": "16:55~17:00", "name": "防長巴士（防府天滿宮 ➔ JR 防府駅）", "badge": "Pass / IC卡",
                "dep_station": "防府天滿宮", "dep_platform": "防府天満宮站牌（往防府駅側）",
                "arr_station": "JR 防府駅前", "arr_platform": "防府站北口下車",
                "tip": "下車進站上「2 番のりば」搭乘 17:19 JR 山陽本線返新山口。"
            },
            {
                "kind": "jr", "time": "17:19~17:35", "name": "JR 山陽本線 普通・新山口／下關方向", "badge": "Pass免費・免劃位",
                "dep_station": "JR 防府駅", "dep_platform": "2 番のりば（新山口・下關方向）",
                "arr_station": "JR 新山口駅", "arr_platform": "在來線 4～6 番のりば",
                "tip": "備案班次：17:56→18:12、18:26→18:44；出站即達 Comfort Hotel 新山口。"
            }
        ]
    },

    # --- Day 9 ---
    {
        "day": 9, "step": 0, "caption": "🚏 秋芳洞巴士乘車處",
        "tag": "DAY 9 ｜ 2027/01/20 (三) 07:35~08:10",
        "title": "JR 新山口駅 ➔ 秋芳洞（防長交通巴士）",
        "legs": [{
            "kind": "bus", "time": "07:35~08:10", "name": "防長交通 路線巴士（往秋芳洞）", "badge": "Pass免費（防長線）",
            "dep_station": "JR 新山口駅 北口", "dep_platform": "北口（在來線口）2 號乘車處",
            "arr_station": "秋芳洞 巴士中心", "arr_platform": "秋芳洞下車",
            "tip": "於飯店寄回黑貓大行李後，至北口 2 號站牌候車，持 JR Pass 免費搭乘。"
        }]
    },
    {
        "day": 9, "step": 2, "caption": "🚏 秋芳洞➔山口巴士",
        "tag": "DAY 9 ｜ 2027/01/20 (三) 10:44~11:38",
        "title": "秋芳洞 ➔ 山口県庁前（中國 JR 巴士秋吉線）",
        "legs": [{
            "kind": "bus", "time": "10:44~11:38", "name": "中國 JR 巴士 秋吉線（往山口駅）", "badge": "Pass免費（秋吉線）",
            "dep_station": "秋芳洞 巴士中心", "dep_platform": "1 號乘車處（①番のりば）",
            "arr_station": "山口県庁前", "arr_platform": "山口県庁前下車",
            "tip": "下車步行約 15 分鐘即達香山公園國寶瑠璃光寺五重塔。"
        }]
    },
    {
        "day": 9, "step": 4, "caption": "🚏 五重塔➔山口巴士",
        "tag": "DAY 9 ｜ 2027/01/20 (三) 12:40~12:53",
        "title": "香山公園五重塔 ➔ JR 山口駅（大內路線社區巴士）",
        "legs": [{
            "kind": "bus", "time": "12:40~12:53", "name": "山口市社區巴士 大內路線（若宮病院行）", "badge": "現金 / IC卡",
            "dep_station": "香山公園五重塔前", "dep_platform": "香山公園五重塔站牌",
            "arr_station": "JR 山口駅前", "arr_platform": "山口站前下車",
            "tip": "備案班次 13:45→13:58；12:53 抵山口站後銜接 13:33 JR 山口線。"
        }]
    },
    {
        "day": 9, "step": 6, "caption": "🚏 山口➔岩國月台",
        "tag": "DAY 9 ｜ 2027/01/20 (三) 13:33~15:49",
        "title": "山口 ➔ 新山口 ➔ 廣島 ➔ 岩國（山口線＋のぞみ34＋山陽線）",
        "legs": [
            {
                "kind": "jr", "time": "13:33~13:59", "name": "JR 山口線 普通（当駅始発・新山口行）", "badge": "Pass免費・免劃位",
                "dep_station": "JR 山口駅", "dep_platform": "1 番（或 2 番）のりば",
                "arr_station": "JR 新山口駅（在來線）", "arr_platform": "在來線 1 番のりば著",
                "tip": "抵新山口後上樓過新幹線轉乘改札往 11 番月台（轉乘 12 分鐘）。"
            },
            {
                "kind": "shinkansen", "time": "14:11~14:42", "name": "JR 山陽新幹線 のぞみ 34 號（東京行）", "badge": "✅ 已劃位：6號車 19D・19E",
                "dep_station": "JR 新山口駅（新幹線）", "dep_platform": "新幹線 11 番のりば（上り）",
                "arr_station": "JR 廣島駅（新幹線）", "arr_platform": "新幹線 14 番のりば著",
                "tip": "抵廣島後過轉乘改札下在來線 1 番月台（轉乘 18 分鐘充裕）。"
            },
            {
                "kind": "jr", "time": "15:00~15:49", "name": "JR 山陽本線 普通・岩國行", "badge": "Pass最後適用日",
                "dep_station": "JR 廣島駅（在來線）", "dep_platform": "在來線 1 番のりば（岩國方向）",
                "arr_station": "JR 岩國駅", "arr_platform": "1～6 番のりば",
                "tip": "15:49 抵岩國站，結束 JR Pass 7 日券最後一天適用行程。"
            }
        ]
    },

    # --- Day 10 ---
    {
        "day": 10, "step": 0, "caption": "🚏 岩國➔錦帶橋巴士",
        "tag": "DAY 10 ｜ 2027/01/21 (四) 08:30~08:45",
        "title": "JR 岩國駅 ➔ 錦帶橋（いわくにバス）",
        "legs": [{
            "kind": "bus", "time": "08:30~08:45", "name": "いわくにバス（岩國站－由宇カープ練習場線）", "badge": "IC卡 / 現金",
            "dep_station": "JR 岩國駅前（西口）", "dep_platform": "1 號乘車處（1番のりば）",
            "arr_station": "錦帶橋 巴士中心", "arr_platform": "錦帶橋下車",
            "tip": "岩國站西口 1 號站牌出發，約 15 分鐘直達錦帶橋巴士中心。"
        }]
    },
    {
        "day": 10, "step": 2, "caption": "🚏 錦帶橋➔岩國巴士",
        "tag": "DAY 10 ｜ 2027/01/21 (四) 11:00~11:20",
        "title": "錦帶橋 ➔ JR 岩國駅（いわくにバス回程）",
        "legs": [{
            "kind": "bus", "time": "11:00~11:20", "name": "いわくにバス（岩國站－新岩國站線・岩國站行）", "badge": "IC卡 / 現金",
            "dep_station": "錦帶橋 巴士中心", "dep_platform": "往岩國駅方向乘車處",
            "arr_station": "JR 岩國駅前", "arr_platform": "岩國站西口下車",
            "tip": "11:20 返抵岩國站取寄放行李，銜接 11:57 JR 山陽本線往宮島口。"
        }]
    },
    {
        "day": 10, "step": 3, "caption": "🚏 岩國➔宮島口月台",
        "tag": "DAY 10 ｜ 2027/01/21 (四) 11:57~12:19",
        "title": "JR 岩國駅 ➔ JR 宮島口駅（JR 山陽本線普通）",
        "legs": [{
            "kind": "jr", "time": "11:57~12:19", "name": "JR 山陽本線 普通・廣島／糸崎方向", "badge": "IC卡・免劃位",
            "dep_station": "JR 岩國駅", "dep_platform": "3・4 番（或 6 番）のりば",
            "arr_station": "JR 宮島口駅", "arr_platform": "3・4 番のりば（上り廣島側）",
            "tip": "出宮島口站過地下道步行 5 分鐘至 JR 西日本宮島渡輪棧橋（約 15 分一班）。"
        }]
    },
    {
        "day": 10, "step": 8, "caption": "🚏 宮島口➔廣島月台",
        "tag": "DAY 10 ｜ 2027/01/21 (四) 15:32~16:01",
        "title": "JR 宮島口駅 ➔ JR 廣島駅（JR 山陽本線普通）",
        "legs": [{
            "kind": "jr", "time": "15:32~16:01", "name": "JR 山陽本線 普通・廣島行（約 15 分一班）", "badge": "IC卡 ¥420",
            "dep_station": "JR 宮島口駅", "dep_platform": "3・4 番のりば（上り廣島方向）",
            "arr_station": "JR 廣島駅", "arr_platform": "2・3 番（或 4～7 番）のりば",
            "tip": "抵廣島站走新幹線口（北口）直結 Hotel Granvia Hiroshima 辦理連住入住。"
        }]
    },

    # --- Day 11 ---
    {
        "day": 11, "step": 0, "caption": "🚏 楓葉巴士乘車處",
        "tag": "DAY 11 ｜ 2027/01/22 (五) 08:30~全日",
        "title": "廣島觀光循環巴士 ひろしまめいぷる〜ぷ（乘車處）",
        "legs": [{
            "kind": "bus", "time": "08:30~全日", "name": "中國 JR 巴士 ひろしまめいぷる〜ぷ", "badge": "✅ 已購1日通票",
            "dep_station": "JR 廣島駅 新幹線口", "dep_platform": "新幹線口（北口）2 號乘車處",
            "arr_station": "廣島城／原爆圓頂／平和公園", "arr_platform": "橘線・綠線・檸檬線均停靠",
            "tip": "從格蘭比亞大飯店下樓出新幹線口即達 2 號站牌！上車出示已購入之手機電子通票。"
        }]
    },

    # --- Day 12 ---
    {
        "day": 12, "step": 0, "caption": "🚏 廣電＋巴士月台",
        "tag": "DAY 12 ｜ 2027/01/23 (六) 06:38~08:56",
        "title": "廣島駅 ➔ 紙屋町西 ➔ 廣島巴士中心 ➔ 安藝高田市役所前",
        "legs": [
            {
                "kind": "bus", "time": "06:38~06:48", "name": "廣島電鐵 6 號線（江波行）", "badge": "IC卡 ¥220",
                "dep_station": "廣島駅（廣電月台）", "dep_platform": "⑥ 番ホーム（6號線・江波行）",
                "arr_station": "紙屋町西電停", "arr_platform": "紙屋町西下車（接 3F 巴士中心）",
                "tip": "下車由 SOGO／Shareo 地下街進大樓搭手扶梯或電梯直上 3F 廣島巴士中心。"
            },
            {
                "kind": "bus", "time": "07:15~08:56", "name": "廣電巴士 吉田線（吉田營業所行）", "badge": "IC卡 / 現金",
                "dep_station": "廣島巴士中心 3F", "dep_platform": "⑧ 番ホーム（8號乘車處）",
                "arr_station": "安藝高田市役所前", "arr_platform": "市役所前下車（步行 5 分至城麓）",
                "tip": "備案班次 07:45→09:26 同樣於 3F 8 號乘車處發車。"
            }
        ]
    },
    {
        "day": 12, "step": 2, "caption": "🚏 吉田➔廣島巴士",
        "tag": "DAY 12 ｜ 2027/01/23 (六) 10:42~12:16",
        "title": "安藝高田市役所前 ➔ 廣島駅（廣電巴士回程）",
        "legs": [{
            "kind": "bus", "time": "10:42~12:16", "name": "廣電巴士 吉田線（往廣島巴士中心／廣島駅）", "badge": "IC卡 / 現金",
            "dep_station": "安藝高田市役所前", "dep_platform": "市役所前站牌（往廣島方向側）",
            "arr_station": "廣島巴士中心／廣島駅", "arr_platform": "抵市區／廣島站下車",
            "tip": "12:16 返抵廣島，回飯店領行李或直往廣島站新幹線月台接 13:18 のぞみ 28 號。"
        }]
    },
    {
        "day": 12, "step": 3, "caption": "🚏 廣島➔福山月台",
        "tag": "DAY 12 ｜ 2027/01/23 (六) 13:18~13:41",
        "title": "JR 廣島駅 ➔ JR 福山駅（山陽新幹線 のぞみ 28 號）",
        "legs": [{
            "kind": "shinkansen", "time": "13:18~13:41", "name": "JR 山陽新幹線 のぞみ 28 號（東京行）", "badge": "✅ 已購自由席（含乘車券）",
            "dep_station": "JR 廣島駅（新幹線）", "dep_platform": "新幹線 14 番（或 13 番）のりば",
            "arr_station": "JR 福山駅（新幹線）", "arr_platform": "新幹線 2 番のりば（上り）",
            "tip": "已購自由席含乘車券（2人 ¥9,020・非指定列車亦可搭）；福山站新幹線僅 1 番（下り）、2 番（上り），出站即見福山城！"
        }]
    },

    # --- Day 13 ---
    {
        "day": 13, "step": 1, "caption": "🚏 福山➔高梁月台",
        "tag": "DAY 13 ｜ 2027/01/24 (日) 09:41~10:47",
        "title": "福山 ➔ 岡山 ➔ 備中高梁（のぞみ12號＋特急やくも7號）",
        "legs": [
            {
                "kind": "shinkansen", "time": "09:41~09:57", "name": "JR 山陽新幹線 のぞみ 12 號（東京行）", "badge": "✅ 已購自由席（通票）",
                "dep_station": "JR 福山駅（新幹線）", "dep_platform": "新幹線 2 番のりば（上り）",
                "arr_station": "JR 岡山駅（新幹線）", "arr_platform": "新幹線 23 番のりば著",
                "tip": "抵岡山過新幹線轉乘改札（不出站）進 2F 在來線大廳，可寄改札內置物櫃再下 2 番。"
            },
            {
                "kind": "ltd", "time": "10:13~10:47", "name": "JR 特急やくも 7 號（当駅始発・出雲市行）", "badge": "✅ 已劃位：4號車 1A・1B",
                "dep_station": "JR 岡山駅（在來線）", "dep_platform": "在來線 2 番のりば（やくも專用）",
                "arr_station": "JR 備中高梁駅", "arr_platform": "2 番のりば（特急主力）",
                "tip": "10:47 抵備中高梁站，銜接 11:30 已預約之備中松山城觀光乘合計程車。"
            }
        ]
    },
    {
        "day": 13, "step": 4, "caption": "🚏 高梁➔岡山月台",
        "tag": "DAY 13 ｜ 2027/01/24 (日) 13:45~14:43",
        "title": "JR 備中高梁駅 ➔ JR 岡山駅（JR 伯備線普通）",
        "legs": [{
            "kind": "jr", "time": "13:45~14:43", "name": "JR 伯備線 普通・岡山行（直達免換車）", "badge": "IC卡・免劃位",
            "dep_station": "JR 備中高梁駅", "dep_platform": "1 番（或 2 番）のりば（岡山方向）",
            "arr_station": "JR 岡山駅", "arr_platform": "在來線 4 番のりば著",
            "tip": "13:10 乘合計程車下山抵站後搭 13:45 直達岡山；出站直結 VIA INN 領寄達行李。"
        }]
    },

    # --- Day 14 ---
    {
        "day": 14, "step": 0, "caption": "🚏 岡山➔備前一宮",
        "tag": "DAY 14 ｜ 2027/01/25 (一) 06:44~06:58",
        "title": "JR 岡山駅 ➔ JR 備前一宮駅（JR 桃太郎線）",
        "legs": [{
            "kind": "jr", "time": "06:44~06:58", "name": "JR 桃太郎線（吉備線）普通・総社行", "badge": "IC卡 ¥210",
            "dep_station": "JR 岡山駅", "dep_platform": "10 番のりば（桃太郎線專用）",
            "arr_station": "JR 備前一宮駅", "arr_platform": "1 番のりば（單線單月台）",
            "tip": "出備前一宮站步行 3 分鐘即達吉備津彥神社。"
        }]
    },
    {
        "day": 14, "step": 2, "caption": "🚏 備前一宮➔吉備津",
        "tag": "DAY 14 ｜ 2027/01/25 (一) 07:45~07:48",
        "title": "JR 備前一宮駅 ➔ JR 吉備津駅（JR 桃太郎線）",
        "legs": [{
            "kind": "jr", "time": "07:45~07:48", "name": "JR 桃太郎線（吉備線）普通・総社行", "badge": "IC卡 ¥150",
            "dep_station": "JR 備前一宮駅", "dep_platform": "1 番のりば（唯一月台）",
            "arr_station": "JR 吉備津駅", "arr_platform": "2 番のりば（下り総社方向）",
            "tip": "吉備津站 1 番往岡山、2 番往總社，兩月台以站內平交道連通。"
        }]
    },
    {
        "day": 14, "step": 4, "caption": "🚏 吉備津➔岡山月台",
        "tag": "DAY 14 ｜ 2027/01/25 (一) 09:29 / 09:56",
        "title": "JR 吉備津駅 ➔ JR 岡山駅（JR 桃太郎線回程）",
        "legs": [{
            "kind": "jr", "time": "09:29 / 09:56", "name": "JR 桃太郎線（吉備線）普通・岡山行", "badge": "IC卡 ¥210",
            "dep_station": "JR 吉備津駅", "dep_platform": "1 番のりば（上り岡山方向）",
            "arr_station": "JR 岡山駅", "arr_platform": "10 番のりば著",
            "tip": "09:44 或 10:11 抵岡山站，回 VIA INN 領大件行李並採買伴手禮。"
        }]
    },
    {
        "day": 14, "step": 6, "caption": "🚏 岡山➔機場巴士",
        "tag": "DAY 14 ｜ 2027/01/25 (一) 12:40~13:10",
        "title": "JR 岡山駅西口 ➔ 岡山桃太郎機場（機場巴士）",
        "legs": [{
            "kind": "bus", "time": "12:40~13:10", "name": "機場利木津巴士（往岡山桃太郎機場）", "badge": "IC卡 / 現金",
            "dep_station": "JR 岡山駅 西口", "dep_platform": "西口 21 號乘車處（21番のりば）",
            "arr_station": "岡山桃太郎機場 (OKJ)", "arr_platform": "出境大廳前下車",
            "tip": "備案班次 13:10 發；抵機場 1F 台灣虎航櫃台報到（IT215 15:55 起飛）。"
        }]
    }
]

if __name__ == "__main__":
    for r in ROUTES_DATA:
        out = f"timetables/platform_d{r['day']}_s{r['step']}.png"
        draw_route_platform_card(r, out)
    print(f"Done! Generated {len(ROUTES_DATA)} route-specific platform cards.")
