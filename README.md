# 증바람 증강 도감 / メイヘム オーグメント図鑑

**▶ [한국어](https://qshovi.github.io/aram-mayhem-augments/?lang=ko) · [日本語](https://qshovi.github.io/aram-mayhem-augments/?lang=ja)**

**롤이 처음이라면 / はじめての方へ** → [한국어](https://qshovi.github.io/aram-mayhem-augments/?lang=ko#start) · [日本語](https://qshovi.github.io/aram-mayhem-augments/?lang=ja#start)

- 칼바람 나락: 아수라장의 증강 효과와 승률, 챔피언별 추천·피할 증강, 스킬 쓰는 법을 한 화면에서 봅니다.
- ランダムミッド: メイヘムのオーグメントの効果と勝率、チャンピオンごとのおすすめ・避けたいオーグメント、スキルの使い方を一覧で見られます。

## 데이터 / データ

- 이름·효과 / 名前・効果: 게임 파일의 한국어·일본어 공식 문구 / ゲーム内の公式テキスト ([CommunityDragon](https://www.communitydragon.org/), Data Dragon)
- 승률 / 勝率: [mayhemmeta.com](https://mayhemmeta.com/)
- 스킬 올리는 순서 / スキルの順番: [OP.GG](https://op.gg/lol/modes/aram-mayhem) (증바람 + 칼바람 실제 게임 / メイヘム + ランダムミッドの実戦データ)

## 다시 만들기

`template.html`(화면)·`start.json`(처음이에요 화면 내용)·`skills.json`(챔피언별 스킬 쓰는 법, 직접 쓴 글)·`data.json`(데이터)을 고친 뒤 `python make.py`를 실행하면 `index.html`이 새로 만들어집니다. `build.py`는 원본 데이터에서 `data.json`을 만드는 스크립트이며, 원본 파일은 저장소에 없습니다.

새 패치가 나오면 `python update.py` 한 줄로 자료 받기부터 `index.html` 만들기까지 합니다. 중간에 실패하면 원래 파일로 되돌립니다. 새 챔피언이 나오면 `skills.json`에 그 챔피언의 글을 먼저 더해야 합니다. 공개는 결과를 확인한 뒤 직접 커밋·푸시합니다.

---

This project isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. League of Legends and Riot Games are trademarks or registered trademarks of Riot Games, Inc.
