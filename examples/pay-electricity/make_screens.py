"""
生成演示用的「仿手机截图」（纯 Pillow 绘制，不含任何真实 App 素材）。
运行： python make_screens.py   ->  在当前目录生成 1.png ~ 5.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "skills", "teach-parents", "scripts"))
from PIL import Image, ImageDraw  # noqa: E402
from teach import font  # noqa: E402  复用同一套字体查找

SW, SH = 1080, 2340
GREEN = (7, 193, 96)
GRAY_BG = (237, 237, 237)
LINE = (222, 222, 222)
DARK = (25, 25, 25)
MID = (130, 130, 130)
HERE = os.path.dirname(os.path.abspath(__file__))


def base(title, back=False, bg=GRAY_BG):
    img = Image.new("RGB", (SW, SH), bg)
    d = ImageDraw.Draw(img)
    # 状态栏
    d.text((60, 52), "9:41", font=font(40, True), fill=DARK, anchor="lm")
    d.rounded_rectangle([930, 38, 1010, 68], radius=8, outline=DARK, width=4)
    d.rectangle([938, 46, 990, 60], fill=DARK)
    # 标题栏
    d.text((SW / 2, 160), title, font=font(50, True), fill=DARK, anchor="mm")
    return img, d


def back_arrow(d):
    d.line([(78, 132), (52, 160), (78, 188)], fill=DARK, width=7, joint="curve")


def tabbar(d, active):
    d.rectangle([0, SH - 200, SW, SH], fill=(247, 247, 247))
    d.line([(0, SH - 200), (SW, SH - 200)], fill=LINE, width=2)
    names = ["消息", "通讯录", "发现", "我"]
    for i, n in enumerate(names):
        cx = SW / 8 * (2 * i + 1)
        col = GREEN if n == active else (60, 60, 60)
        d.rounded_rectangle([cx - 34, SH - 170, cx + 34, SH - 106], radius=14, outline=col, width=6)
        d.text((cx, SH - 70), n, font=font(34), fill=col, anchor="mm")


def avatar(d, x, y, s, color, ch):
    d.rounded_rectangle([x, y, x + s, y + s], radius=18, fill=color)
    d.text((x + s / 2, y + s / 2), ch, font=font(int(s * 0.45), True), fill="white", anchor="mm")


def screen1():
    img, d = base("消息")
    d.rectangle([0, 230, SW, SH - 200], fill="white")
    chats = [("家", "相亲相爱一家人", "妈妈：晚上回来吃饭吗", (255, 150, 60)),
             ("王", "王阿姨", "[语音] 12\"", (90, 160, 230)),
             ("广", "广场舞队", "李姐：明天早上七点老地方", (230, 90, 120)),
             ("社", "幸福社区服务", "关于本月水电缴费的通知", (60, 180, 140)),
             ("儿", "儿子", "[图片]", (120, 120, 220)),
             ("医", "市人民医院", "您的预约已成功", (40, 150, 200)),
             ("超", "楼下超市", "鸡蛋到货了", (240, 170, 40))]
    y = 240
    for ch, name, msg, col in chats:
        avatar(d, 44, y + 30, 130, col, ch)
        d.text((210, y + 62), name, font=font(46), fill=DARK, anchor="lm")
        d.text((210, y + 132), msg, font=font(36), fill=MID, anchor="lm")
        d.text((1030, y + 62), "下午3:20", font=font(30), fill=(170, 170, 170), anchor="rm")
        y += 190
        d.line([(210, y), (SW, y)], fill=LINE, width=2)
    tabbar(d, "消息")
    img.save(os.path.join(HERE, "1.png"))


def screen2():
    img, d = base("")
    d.rectangle([0, 100, SW, 520], fill="white")
    avatar(d, 70, 260, 170, (255, 150, 60), "妈")
    d.text((290, 300), "张秀兰", font=font(56, True), fill=DARK, anchor="lm")
    d.text((290, 380), "账号：zhangxl_1960", font=font(36), fill=MID, anchor="lm")
    items = [[("服务", GREEN)], [("收藏", (250, 160, 40)), ("朋友圈", (60, 130, 230)), ("卡包", (60, 130, 230)),
                                 ("表情", (250, 190, 40))], [("设置", (60, 130, 230))]]
    y = 550
    for group in items:
        for n, col in group:
            d.rectangle([0, y, SW, y + 160], fill="white")
            d.rounded_rectangle([60, y + 50, 120, y + 110], radius=12, fill=col)
            d.text((170, y + 80), n, font=font(46), fill=DARK, anchor="lm")
            d.line([(1000, y + 62), (1020, y + 80), (1000, y + 98)], fill=(190, 190, 190), width=5)
            y += 160
            d.line([(170, y), (SW, y)], fill=LINE, width=2)
        y += 30
    tabbar(d, "我")
    img.save(os.path.join(HERE, "2.png"))


def screen3():
    img, d = base("服务", bg=GRAY_BG)
    back_arrow(d)
    d.rounded_rectangle([40, 260, SW - 40, 640], radius=24, fill=GREEN)
    for i, n in enumerate(["收付款", "钱包"]):
        cx = SW / 4 * (2 * i + 1)
        d.rounded_rectangle([cx - 60, 340, cx + 60, 460], radius=20, outline="white", width=7)
        d.text((cx, 540), n, font=font(44, True), fill="white", anchor="mm")
    d.rounded_rectangle([40, 690, SW - 40, 1640], radius=24, fill="white")
    d.text((90, 760), "生活服务", font=font(40, True), fill=MID, anchor="lm")
    grid = [("手机充值", (60, 130, 230)), ("生活缴费", (250, 140, 30)), ("医疗健康", (230, 70, 80)),
            ("城市服务", (40, 170, 120)), ("火车票机票", (60, 130, 230)), ("打车出行", (250, 160, 40)),
            ("理财通", (230, 160, 40)), ("保险服务", (60, 170, 200)), ("公益", (230, 90, 120))]
    for i, (n, col) in enumerate(grid):
        r, c = divmod(i, 3)
        cx = 40 + (SW - 80) / 6 * (2 * c + 1)
        cy = 910 + r * 250
        d.rounded_rectangle([cx - 52, cy - 70, cx + 52, cy + 34], radius=22, fill=col)
        d.text((cx, cy + 90), n, font=font(38), fill=DARK, anchor="mm")
    img.save(os.path.join(HERE, "3.png"))


def screen4():
    img, d = base("生活缴费")
    back_arrow(d)
    d.rectangle([0, 240, SW, 360], fill="white")
    d.text((60, 300), "当前城市：南京  ▾", font=font(42), fill=DARK, anchor="lm")
    items = [("电费", (250, 170, 30), "国网江苏省电力公司"), ("水费", (60, 150, 230), "南京水务集团"),
             ("燃气费", (240, 100, 60), "港华燃气"), ("固话宽带", (120, 120, 220), "中国电信"),
             ("有线电视", (60, 170, 140), "江苏有线")]
    y = 400
    for n, col, org in items:
        d.rectangle([0, y, SW, y + 200], fill="white")
        d.ellipse([60, y + 50, 160, y + 150], fill=col)
        d.text((200, y + 75), n, font=font(50, True), fill=DARK, anchor="lm")
        d.text((200, y + 140), org, font=font(34), fill=MID, anchor="lm")
        d.line([(1000, y + 82), (1020, y + 100), (1000, y + 118)], fill=(190, 190, 190), width=5)
        y += 200
        d.line([(200, y), (SW, y)], fill=LINE, width=2)
    img.save(os.path.join(HERE, "4.png"))


def screen5():
    img, d = base("电费")
    back_arrow(d)
    d.rectangle([0, 240, SW, 900], fill="white")
    d.text((60, 310), "缴费单位", font=font(42), fill=MID, anchor="lm")
    d.text((1020, 310), "国网江苏省电力公司", font=font(42), fill=DARK, anchor="rm")
    d.line([(60, 380), (SW - 60, 380)], fill=LINE, width=2)
    d.text((60, 460), "缴费户号", font=font(42), fill=MID, anchor="lm")
    d.rounded_rectangle([60, 520, SW - 60, 660], radius=16, fill=(246, 246, 246), outline=LINE, width=2)
    d.text((100, 590), "请输入户号（在电费单上）", font=font(40), fill=(180, 180, 180), anchor="lm")
    d.text((60, 760), "我的户号：暂无", font=font(36), fill=MID, anchor="lm")
    d.rounded_rectangle([60, 1060, SW - 60, 1200], radius=18, fill=GREEN)
    d.text((SW / 2, 1130), "下一步", font=font(50, True), fill="white", anchor="mm")
    img.save(os.path.join(HERE, "5.png"))


if __name__ == "__main__":
    for f in (screen1, screen2, screen3, screen4, screen5):
        f()
    print("演示截图已生成：1.png ~ 5.png")
