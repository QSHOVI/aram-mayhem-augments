# 증바람 증강 도감 / メイヘム オーグメント図鑑

**▶ [한국어](https://qshovi.github.io/aram-mayhem-augments/?lang=ko) · [日本語](https://qshovi.github.io/aram-mayhem-augments/?lang=ja)**

**롤이 처음이라면 / はじめての方へ** → [한국어](https://qshovi.github.io/aram-mayhem-augments/?lang=ko#start) · [日本語](https://qshovi.github.io/aram-mayhem-augments/?lang=ja#start)

- 칼바람 나락: 아수라장의 증강 효과와 승률, 챔피언별 추천·피할 증강, 스킬 쓰는 법을 한 화면에서 봅니다.
- ランダムミッド: メイヘムのオーグメントの効果と勝率、チャンピオンごとのおすすめ・避けたいオーグメント、スキルの使い方を一覧で見られます。

## 저절로 뜨게 하기 / 自動で開く (Windows)

[`aram-window.cmd`](https://qshovi.github.io/aram-mayhem-augments/aram-window.cmd)를 받아 한 번 실행하면, 그다음부터 증바람에서 챔피언을 고를 때 그 챔피언 화면이 저절로 뜹니다. 컴퓨터를 켤 때 같이 켜집니다.

**받는 법·켜는 법 → [https://qshovi.github.io/aram-mayhem-augments/?lang=ko#app](https://qshovi.github.io/aram-mayhem-augments/?lang=ko#app)**

- 모니터 1대: 게임이 시작되면 숨고, 게임 중에는 F9로 보이기·숨기기. 계속 띄우려면 시계 옆 아이콘 오른쪽 클릭 → 「게임 중에도 계속 띄우기」. 2대: 옆 화면에 계속 떠 있습니다. F9를 눌러도 안 보이면 게임 설정에서 창 모드를 「테두리 없음」으로 바꾸세요.
- 끄기·제거: 작업 표시줄 오른쪽 알림 영역 아이콘의 메뉴.
- 이 컴퓨터의 롤 클라이언트에서 언어, 게임 모드, 고른 챔피언을 읽기만 합니다. 게임 자체는 건드리지 않습니다.

[`aram-window.cmd`](https://qshovi.github.io/aram-mayhem-augments/aram-window.cmd) をダウンロードして一度実行すると、次からはメイヘムでチャンピオンを選んだときに、そのチャンピオンのページが自動で開きます。PCの起動時に自動で立ち上がります。

**ダウンロードとはじめかた → [https://qshovi.github.io/aram-mayhem-augments/?lang=ja#app](https://qshovi.github.io/aram-mayhem-augments/?lang=ja#app)**

- モニター1台: 試合が始まると隠れ、試合中はF9で表示・非表示。ずっと表示するには、時計の横のアイコンを右クリック →「試合中も表示したままにする」。2台: となりの画面に表示したままになります。F9を押しても見えないときは、ゲームの設定でウィンドウモードを「外枠無しモード」に変えてください。
- 終了・削除: タスクバー右側の通知領域にあるアイコンのメニューから。
- このPCのLoLクライアントから言語、ゲームモード、選んだチャンピオンを読み取るだけです。ゲーム本体には触れません。

## 데이터 / データ

- 이름·효과 / 名前・効果: 게임 파일의 한국어·일본어 공식 문구 / ゲーム内の公式テキスト ([CommunityDragon](https://www.communitydragon.org/), Data Dragon)
- 승률 / 勝率: [mayhemmeta.com](https://mayhemmeta.com/)
- 스킬 올리는 순서 / スキルの順番: [OP.GG](https://op.gg/lol/modes/aram-mayhem) (증바람 + 칼바람 실제 게임 / メイヘム + ランダムミッドの実戦データ)

## 다시 만들기

`template.html`(화면)·`start.json`(처음이에요 화면 내용)·`skills.json`(챔피언별 스킬 쓰는 법, 직접 쓴 글)·`data.json`(데이터)을 고친 뒤 `python make.py`를 실행하면 `index.html`이 새로 만들어집니다. `build.py`는 원본 데이터에서 `data.json`을 만드는 스크립트이며, 원본 파일은 저장소에 없습니다.

새 패치가 나오면 `python update.py` 한 줄로 자료 받기부터 `index.html` 만들기까지 합니다. 중간에 실패하면 원래 파일로 되돌립니다. 새 챔피언이 나오면 `skills.json`에 그 챔피언의 글을 먼저 더해야 합니다. 공개는 결과를 확인한 뒤 직접 커밋·푸시합니다.

---

This project isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. League of Legends and Riot Games are trademarks or registered trademarks of Riot Games, Inc.
