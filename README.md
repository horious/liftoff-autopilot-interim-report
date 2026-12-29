# Neural Autonomous Flight in a Commercial Drone Racing Game

Interim report, 30 December 2026.

- English: [read on GitHub](paper_en.md) · [PDF](paper_en.pdf)
- 한국어: [GitHub에서 읽기](paper_ko.md) · [PDF](paper_ko.pdf)

## Summary

Neural pilots fly the drone racing game Liftoff from the outside, through the same joystick input a human uses. The game is not modified.

- **Phase 1, flying from game state.** A GPU simulator fitted from measurement flights, PPO, and a search over weights on finish time. On the main course (Know It All, three laps): 20.97 s with battery drain off (best human on the leaderboard 26.97 s) and 31.87 s with battery drain on (best human 41.84 s). Real flights faster than the best human time on ten more maps.
- **Phase 2, flying from the screen alone.** Five courses finished, one of them never used in training. Only one of six held-out test courses was finished, and speed is capped at 9 m/s.

The report also lists what failed and where our own measurement procedure hid the results.

## 요약

드론 레이싱 게임 Liftoff를 고치지 않고, 사람과 같은 조이스틱 입력으로 신경망이 조종한다.

- **1단계, 게임 상태로 비행.** 측정 비행으로 맞춘 GPU 시뮬레이터, PPO, 완주 시간만 보는 가중치 탐색. 주 코스(Know It All, 3바퀴)에서 배터리 끔 20.97초(사람 1위 26.97초), 배터리 켬 31.87초(사람 1위 41.84초). 새 맵 10개에서도 사람 1위보다 빠른 실제 비행.
- **2단계, 화면만 보고 비행.** 코스 5곳 완주, 그중 하나는 학습에 쓰지 않은 코스. 미리 빼 둔 시험 코스는 6곳 중 1곳만 완주했고 속도는 초속 9 m로 묶여 있다.

실패한 시도와, 측정 방법의 오류가 결과를 가렸던 사례도 함께 적었다.

## Notes

- This is an interim report, not a peer-reviewed paper. Samples in phase 2 are small (1–17 flights per course).
- No time was submitted to any leaderboard.
- The 22 references were checked against arXiv, publisher, proceedings and repository pages on 30 December 2026. The Nature page of [1] could not be opened, so that entry and the statements about it rest on search results.
- The text, figures and experiments were produced with an AI coding agent under the direction of one person, as described in Section 3 of the report.
- Liftoff is a product of LuGus Studios. This project is unofficial and not affiliated with the studio. Game screenshots appear in Figures 4, 5 and 7.

## Files

| File | Contents |
|---|---|
| `paper_en.md`, `paper_ko.md` | the report as Markdown |
| `paper_en.pdf`, `paper_ko.pdf` | the report as PDF (10 pages, A4) |
| `figs/` | figures used by the Markdown version |
