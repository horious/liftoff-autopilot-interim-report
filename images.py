"""논문에 넣는 화면 그림 만들기(번호 붙이기, 자르기). 읽기만 하고 figs/ 에 쓴다."""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "figs")
FONT = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 34)


def screen():
    im = Image.open(os.path.join(OUT, "src_pole_position_eh26.jpg")).convert("RGB")
    # 게임 안 이름표는 흐리게
    box = (1690, 500, 1910, 565)
    im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(9)), box)
    d = ImageDraw.Draw(im)
    marks = [  # 번호, 표시 자리, 가리키는 자리
        (1, (700, 195), (800, 195)),      # 나침반
        (2, (1620, 140), (1720, 140)),    # ALT, SPD
        (3, (700, 440), (850, 470)),      # 수평 점선
        (4, (1180, 620), (1036, 638)),    # 흰 원
        (5, (1420, 700), (1290, 690)),    # 빗금
        (6, (790, 790), (922, 676)),      # 초록 안내
        (7, (700, 1000), (830, 1000)),    # 스틱 표시
    ]
    for n, (x, y), (tx, ty) in marks:
        d.line([(x, y), (tx, ty)], fill=(0, 0, 0), width=7)
        d.line([(x, y), (tx, ty)], fill=(255, 255, 255), width=3)
        r = 27
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=(0, 0, 0), width=4)
        w = d.textlength(str(n), font=FONT)
        d.text((x - w / 2, y - 25), str(n), fill=(0, 0, 0), font=FONT)
    im = im.resize((1440, 810), Image.LANCZOS)
    im.save(os.path.join(OUT, "screen.jpg"), quality=88)


def paint():
    im = Image.open(os.path.join(ROOT, "data", "vis_kia", "ring", "paintcmp.png")).convert("RGB")
    w, h = im.size
    r = h // 4
    rows = [im.crop((0, r * i, w, r * (i + 1))) for i in (1, 3)]
    out = Image.new("RGB", (w, r * 2 + 8), (255, 255, 255))
    out.paste(rows[0], (0, 0)); out.paste(rows[1], (0, r + 8))
    d = ImageDraw.Draw(out)
    d.rectangle([w // 2 - 3, 0, w // 2 + 3, out.size[1]], fill=(255, 255, 255))
    for box in ((688, 203, 766, 227), (688, 643, 766, 667)):  # 게임 안 이름표는 흐리게
        out.paste(out.crop(box).filter(ImageFilter.GaussianBlur(5)), box)
    out.save(os.path.join(OUT, "paint.jpg"), quality=86)


if __name__ == "__main__":
    screen(); paint()
