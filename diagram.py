"""그림 1(구성도) SVG 만들기. 한글·영어."""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs")

T = {
    "ko": dict(
        a="1단계 · 게임이 주는 상태로 비행", b="2단계 · 게임 화면만 보고 비행",
        a1=("Liftoff 게임", "물리는 공개되지 않음"), a2=("측정 비행", "호버·추력·회전·지연·배터리"),
        a3=("GPU 배치 시뮬레이터", "100 Hz · 8,192대 동시"), a4=("PPO → 진화 탐색", "완주 시간으로 가중치 탐색"),
        a5=("정책 MLP 3×256", "상태 46~49값 → 스틱 4축"),
        loop="실제 게임 비행: 텔레메트리(UDP, 100 Hz) → 정책 → 가상 조이스틱. 시뮬과 2 % 넘게 어긋나면 다시 측정",
        b1=("게임 화면", "768×432 · 60장/초"), b2=("화면 표시 읽기", "수평선·숫자·흰 원·빗금"),
        b3=("장면 인식망", "안내선·거리·게이트·높이"), b4=("관측", "63값"),
        b5=("조종망 MLP 3×256", "시뮬 PPO + 인식 오차 모형"), b6=("스틱 4축", "가상 조이스틱 100 Hz"),
        priv="텔레메트리와 게임 충돌체: 학습 정답과 채점에만 쓰고 비행 중에는 입력하지 않음",
    ),
    "en": dict(
        a="Phase 1 · flying from game state", b="Phase 2 · flying from the screen only",
        a1=("Liftoff game", "physics not disclosed"), a2=("Identification flights", "hover, thrust, rates, latency, battery"),
        a3=("GPU batch simulator", "100 Hz · 8,192 drones"), a4=("PPO → evolution search", "search weights on finish time"),
        a5=("Policy MLP 3×256", "46–49 state values → 4 sticks"),
        loop="Real game flights: telemetry (UDP, 100 Hz) → policy → virtual joystick. Re-identify when sim and game differ by more than 2 %",
        b1=("Game screen", "768×432 · 60 fps"), b2=("Read on-screen display", "horizon, digits, ring, hatch"),
        b3=("Scene network", "race line, ranges, gate, height"), b4=("Observation", "63 values"),
        b5=("Control MLP 3×256", "PPO in sim + perception-error model"), b6=("4 stick axes", "virtual joystick, 100 Hz"),
        priv="Telemetry and game colliders: used only for training labels and scoring, never as flight input",
    ),
}

INK, SUB, LINE, FILL, FILL2 = "#111", "#444", "#555", "#f3f6fb", "#fdf3ec"


def box(x, y, w, h, t, fill=FILL, bold=True):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{LINE}" stroke-width="1"/>'
    cy = y + h / 2
    s += (f'<text x="{x + w / 2}" y="{cy - 3}" text-anchor="middle" font-size="13.5" '
          f'font-weight="{700 if bold else 500}" fill="{INK}">{t[0]}</text>')
    s += f'<text x="{x + w / 2}" y="{cy + 14}" text-anchor="middle" font-size="11" fill="{SUB}">{t[1]}</text>'
    return s


def arrow(x1, y1, x2, y2, dash=False):
    d = ' stroke-dasharray="5 4"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.3"{d} '
            f'marker-end="url(#ah)"/>')


def make(lang):
    t = T[lang]
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 322" font-family="Noto Sans KR, Malgun Gothic, sans-serif">',
         f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
         f'<path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker></defs>']
    s.append(f'<text x="4" y="16" font-size="13" font-weight="700" fill="{INK}">{t["a"]}</text>')
    xs = [4, 200, 404, 608, 806]; ws = [160, 168, 168, 162, 190]
    for k, x, w in zip(("a1", "a2", "a3", "a4", "a5"), xs, ws):
        s.append(box(x, 28, w, 56, t[k]))
    for i in range(4):
        s.append(arrow(xs[i] + ws[i] + 2, 56, xs[i + 1] - 3, 56))
    # 실제 비행 고리
    s.append(f'<path d="M901,84 V110 H84 V87" fill="none" stroke="{LINE}" stroke-width="1.3" marker-end="url(#ah)"/>')
    s.append(f'<rect x="150" y="100" width="690" height="20" fill="white"/>')
    s.append(f'<text x="495" y="114.5" text-anchor="middle" font-size="11.2" fill="{SUB}">{t["loop"]}</text>')

    s.append(f'<text x="4" y="152" font-size="13" font-weight="700" fill="{INK}">{t["b"]}</text>')
    s.append(box(4, 176, 160, 56, t["b1"], FILL2))
    s.append(box(206, 162, 196, 40, t["b2"], FILL2))
    s.append(box(206, 208, 196, 40, t["b3"], FILL2))
    s.append(box(446, 176, 110, 56, t["b4"], FILL2))
    s.append(box(598, 176, 208, 56, t["b5"], FILL2))
    s.append(box(848, 176, 148, 56, t["b6"], FILL2))
    s.append(arrow(166, 196, 203, 184)); s.append(arrow(166, 212, 203, 226))
    s.append(arrow(404, 184, 443, 196)); s.append(arrow(404, 226, 443, 212))
    s.append(arrow(558, 204, 595, 204)); s.append(arrow(808, 204, 845, 204))
    s.append(f'<rect x="206" y="282" width="600" height="30" rx="5" fill="white" stroke="{LINE}" stroke-width="1" stroke-dasharray="5 4"/>')
    s.append(f'<text x="506" y="301.5" text-anchor="middle" font-size="11.2" fill="{SUB}">{t["priv"]}</text>')
    s.append(arrow(304, 281, 304, 251, True)); s.append(arrow(702, 281, 702, 235, True))
    s.append("</svg>")
    open(os.path.join(OUT, f"sys_{lang}.svg"), "w", encoding="utf-8").write("\n".join(s))


if __name__ == "__main__":
    make("ko"); make("en")
