# SecPaper Atlas

セキュリティ研究論文のPDFをローカルで解析し、メタデータ抽出・AI分類・検索・Human Review・評価を行う研究支援ツール。

このREADMEは、このソースに含まれるFavorite / Read Later、Folders / Notesなどの機能を説明する。元PDFを変更せず、AIの予測と人間のレビュー値を分離して保存する。標準の分類先はローカルOllamaで、`qwen3:4b`を設定例とする。

## Features

- **PDF extraction:** PyMuPDFでタイトル・著者・年・Abstract・Keywordsを抽出。抽出品質に問題がある入力は分類前にレビュー待ちにする。
- **Duplicate detection:** SHA-256で内容が同じPDFの重複登録を防ぐ。
- **Local LLM classification:** Ollama / `qwen3:4b`で8カテゴリ、Tags、Methods、Target Vulnerabilities、Relevanceを提案する。
- **Structured JSON + Pydantic validation:** 共通スキーマで出力を検証し、不正な応答を保存可能な分類結果として扱わない。
- **SQLite + Streamlit dashboard:** 論文一覧・詳細・件数・カテゴリ分布を表示し、キーワード検索とカテゴリ・タグ・手法・脆弱性・Relevance・状態・年のフィルタを提供する。
- **Favorite / Read Later:** 一覧のチェック欄と詳細のトグルでお気に入り・後で読むキューを即保存。状態はローカルSQLiteへ永続化され、各フィルタと両方のAND絞り込みを既存検索に組み合わせられる。AI分類・Human Review・Ground Truthとは別の利用者管理データ。
- **Human Review:** AI predictionとHuman値を別々に保持。明示的なレビュー保存でHuman値を作成し、再分類でも人間の修正と過去のAI出力を保持する。
- **Folders / Notes:** 複数フォルダへの整理と論文ごとの読書メモを保存する。
- **Multilingual UI:** 画面の操作表示を日本語・英語・韓国語に切り替える。論文本体や保存済みの自由記述は翻訳しない。
- **PDF quick access:** 登録したPDFをファイル名とSHA-256で確認し、アプリを動かすPCの既定ブラウザで開く。改名すると同じ内容でも登録名で見つからず、開けない場合がある。
- **Evaluation:** CSVまたは保存済みprovider/model別の分類履歴をHumanラベルと比較するPrimary Category評価CLI。固定済みの評価データを使う5項目の評価モードもある。
- **Optional OpenAI provider:** 明示的に選択した場合だけ、限定した論文情報を外部APIへ送信する。

## Screenshots

公開用スクリーンショットは未掲載。ダッシュボード、論文一覧・詳細、分類結果、Favorite / Read Later、Folders / Notesを、公開可能な架空データで撮影することを想定している。

## Folders / フォルダとNotes / ノート

サイドバーの「＋ 新しいフォルダ」から好きな名前でフォルダを作成し、
論文詳細の「フォルダ」で複数選択して保存する。1本の論文を複数のフォルダに整理できる。
サイドバーでフォルダを開くと所属論文だけを表示し、Favorite・Read Later・キーワード・
カテゴリ・Relevanceなどのフィルターも併用できる。「すべての論文」で全体へ戻る。

「フォルダの管理」から名前変更・削除ができる。名前は前後の空白を除き1〜100文字。
空白だけの名前や、大小文字やUnicodeの正準等価な表記だけが異なる重複は拒否する。
削除は対象フォルダ名を確認してチェックした後に実行する。
削除されるのはフォルダと所属情報だけで、論文・分類・Favorite・Read Later・ノートは保持する。

論文詳細の「ノート」に自由な読書メモを入力し、「ノートを保存」で保存できる（最大10000文字）。
空欄を保存するとメモを消せる。ノートとフォルダは独立して保存され、どちらも分類器には送信しない。


## Why I Built This

研究テーマ候補や関連するセキュリティ論文を整理する際、論文数の増加に伴って手作業の分野分類や関連研究の優先順位付けが難しくなった。ファイル名だけでは研究対象・手法・脆弱性が分からないため、AIが分類案を出し、人間が根拠を確認して整理できるライブラリを作成した。

## Architecture

```mermaid
flowchart LR
    A["PDF: read only"] --> B["SHA-256 and metadata extraction"]
    B --> C{"Input quality"}
    C -->|usable| D{"Classifier provider"}
    C -->|needs review| G[("SQLite")]
    D -->|local| E["Ollama"]
    D -->|opt-in| F["OpenAI API"]
    D -->|not configured| G
    E --> V["Pydantic validation"]
    F --> V
    V -->|result or failure| G
    G --> H["Streamlit search and browsing"]
    H --> I["Human Review and organization"]
    I -->|separate user values| G
    G --> J["Evaluation CLI"]
    K["Human reference labels"] --> J
```

抽出・分類・保存・UIを分離し、PDFごとに失敗を処理する。SQLiteは値をパラメータ化して扱い、正規化したラベル表で検索する。分類履歴にAI原値とprovider/modelを保持し、Human Reviewでは人間用の値だけを更新する。詳細は[Architecture](docs/ARCHITECTURE.md)を参照。

## Classification Categories

- Authentication
- Session Management
- Authorization
- Token Security
- OAuth / OIDC / SSO
- Account Management
- Vulnerability Assessment
- Other Security

Relevance A / B / Cはセッション安全性を中心とする研究関心との関連度であり、論文の品質評価ではない。

## Evaluation

v0.1.1では`qwen3:4b`の保存済み分類と、人間がRubric v1に基づいて作成したGround Truthを比較した。

| 指標（一致件数 / 8） | Baseline | Final Prompt |
|---|---:|---:|
| Primary Category | 8/8 | 8/8 |
| Relevance | 4/8 | 4/8 |
| Tags: exact match | 0/8 | 0/8 |
| Methods: exact match | 0/8 | 0/8 |
| Target Vulnerabilities: exact match | 2/8 | 6/8 |

Baselineは**8本のみのpilot evaluation**。出現CategoryはAuthentication（1本）、Session Management（4本）、Vulnerability Assessment（3本）の3種類で、他の5カテゴリは未評価。これは`qwen3:4b`の一般性能を示す結果ではない。

同じ8本の誤りを使ってPromptを調整したため、Finalとの比較は**development-set comparison**であり、独立したtest setの評価ではない。Target Vulnerabilitiesの完全一致は増えたが、Tags / Methods / Relevanceには課題が残る。Confidenceはモデルの自己申告値で、校正済み確率ではない。

8本の多項目集計は当時のローカル補助スクリプトによる。現在の公開CLIには、CSVまたはDB履歴を使うPrimary Category評価と、固定済み入力を使う5項目の評価モードがある。後者は所定の40件を含む固定資料一式（manifest・承認済み参照ラベル・分割・評価手順の4つのJSON）から32件を採点する。公開CSVは列名のみで、公開ファイルだけから当時の結果を再計算することはできない。

別途、調整に使った8本を除外した**32本の固定heldout評価**も記録している。Primary Categoryは24/32、Relevanceは3/32が一致し、集合の完全一致はTags 0/32、Methods 5/32、Target Vulnerabilities 14/32だった。空集合同士も完全一致に含まれる。参照ラベルはAI支援の下書きを1人の人間が確認・承認したもので、予測への完全な非露出を保証できない手続き上の逸脱もある。小規模かつ不均衡な結果として解釈する。

評価条件・途中の変動・限界は[Evaluation Results](docs/EVALUATION_RESULTS.md)、手順は[Evaluation](docs/EVALUATION.md)、判断基準は[Evaluation Rubric](docs/EVALUATION_RUBRIC.md)に記録している。個別のGround Truthと作業ファイルは公開対象外。

## Local-first / Privacy

- デフォルトはOllamaによるローカル分類。論文内容を外部APIへ送らずに利用できる。
- ローカルproviderはloopbackのみを許可し、proxy設定を使用せず、redirect・cloud model参照を拒否する。Ollamaサーバーのcloud機能も無効化して利用する。
- OpenAI providerはoptional。送信対象は抽出したtitle・abstract・keywords、およびAbstract欠落時だけの短いIntroduction excerptに限定し、PDFや全文は送らない。自動的なOpenAIへの切り替えは行わない。
- API KeyはGitから除外する`.env`で管理する。`.env.example`はSecretを含まない設定例。
- PDF・実DB・logs・ローカル評価データはGit管理対象外。元PDFは読み取り専用で扱う。
- SQLiteにはメタデータ、ノートや登録時のパスなどが保存されるため、DB自体も私的データとして扱う。単一利用者向けであり、信頼できないネットワークへStreamlitを公開する運用は想定していない。

ソフトウェア導入・モデルのダウンロード・更新は別途ネットワークを使用する。

## AI Usage

**AI分類**は提案、**Human Review**は利用者による修正、**Ground Truth**は固定したRubricに基づく参照ラベル、**評価**は両者の比較として区別する。Human Reviewを自動的に独立したGround Truthとして確定しない。開発時のCodex支援と、評価ごとの参照ラベル作成方法は[AI Usage](docs/AI_USAGE.md)に記載している。

## Tech Stack

| 技術 | 役割 |
|---|---|
| Python / Streamlit | パイプラインとWeb UI |
| SQLite | メタデータ、分類履歴、レビュー、利用者の整理情報をローカル保存 |
| PyMuPDF | PDFの読み取りとテキスト・レイアウト抽出 |
| Pydantic | 分類出力の構造と値を検証 |
| Ollama / `qwen3:4b` | ローカル分類と設定例のモデル |
| httpx / OpenAI SDK | ローカル通信 / 明示選択時の外部API通信 |
| pytest | 自動テスト |

## Setup

Windows / PowerShellでの手順。[Ollama](https://ollama.com/download)とPythonを用意する。CI設定はPython 3.12を使用し、手元のPython 3.13での検証結果は[Testing](#testing)に記載する。他のバージョンの動作はここでは保証しない。

1. リポジトリをcloneし、プロジェクトのルートで仮想環境と設定を用意する。ZIP展開でも利用できる。

   ```powershell
   git clone https://github.com/ryouta-gidou-sec/SecPaper-Atlas.git
   Set-Location SecPaper-Atlas
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
   ```

   Windowsで依存導入時に深いパスを示す `No such file or directory` が出た場合は、短いパスの場所にcloneして再実行することを検討する。

2. Ollamaをインストールした後、タスクトレイから終了する。Windowsのユーザー環境変数に`OLLAMA_NO_CLOUD=1`、`OLLAMA_HOST=127.0.0.1:11434`を設定し、Ollamaを再起動する。[公式の環境変数設定手順](https://docs.ollama.com/faq#setting-environment-variables-on-windows)を参照。アプリの`.env`だけではOllamaサーバーの設定は変わらない。

3. 新しいPowerShellをルートで開き、モデルを明示的に取得する。

   ```powershell
   ollama pull qwen3:4b
   ollama list
   ```

4. `.env`の`CLASSIFIER_PROVIDER=local`、`LOCAL_LLM_MODEL=qwen3:4b`、`LOCAL_LLM_BASE_URL=http://127.0.0.1:11434`を確認する。モデル名にはコード上のデフォルトがないため、設定が必要。

5. 手元のPDFを`papers/inbox/`へコピーし、アプリを起動する。

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

6. サイドバーで**有効なプロバイダーとモデル**を確認する。環境変数は同名の `.env` 設定より優先され、空の環境変数も優先される。変更後はアプリを停止し、更新した環境から起動し直す。OpenAIを選びキーが設定されている場合、チェック中のスキャンでAPI送信を許可する。許可を取り消すにはチェックを外す。
7. 「papers/inboxをスキャン」（Scan papers/inbox）を選択する。「論文の詳細を開く」→「人による修正」（Human correction）→「修正を保存」でレビューする。キーワード検索の対象はタイトル・要旨・有効なタグ・対象脆弱性。

ルートでの通常起動は `.streamlit/config.toml` により `127.0.0.1` で待ち受け、利用統計を無効化する。設定の上書きやポート転送は避ける。同じPC内の別プロセスからのアクセスを防ぐ認証機能はない。

DBは既定で`data/papers.db`、ログは`logs/`へ自動作成する。`DATABASE_PATH`でDBの場所を変更できる。

Ollamaをまだ使わない場合もアプリを起動し、保存済みの論文を閲覧できる。`LOCAL_LLM_MODEL`が環境変数と`.env`の両方で未設定なら、スキャン時に分類器の設定エラーが表示され、入力品質を満たす論文は分類せず`pending`で保存される。品質確認が必要な場合は`needs_review`になる。モデル名が設定されていても接続や応答に問題があれば`failed`になる。再スキャンでこれらを再試行し、分類済みの同一hashはスキップする。導入とトラブル対応は[Local LLM](docs/LOCAL_LLM.md)を参照。

OpenAIを使う場合は`.env`で`CLASSIFIER_PROVIDER=openai`と`OPENAI_API_KEY`、`OPENAI_MODEL`を設定する。`OPENAI_BASE_URL` が設定されているとSDKの宛先が変わり得る。警告が出たら送信前に設定元を確認する。APIキーや接続先URLは画面で共有しない。分類リクエストにはモデル指定・指示・出力スキーマと、論文ごとのタイトル（最大500字）、要旨（最大6,000字）、キーワード（最大30件）、要旨がない場合だけ導入部の抜粋（最大2,500字）が含まれる。抽出時の誤混入までは防げないため、送信を許可された資料だけを扱う。通常の再スキャンも再試行対象を送信し得る。

### DBの保存先・バックアップ・復元

- `DATABASE_PATH` 未指定時はプロジェクト直下の `data/papers.db`。明示した相対パスはプロセスの作業ディレクトリ基準。inbox配下は拒否する。個人用の非公開ディレクトリを使う。保存先を変更しても既存DBは移動しない。指定先がなければ空DBが作られる。
- **更新前**に、環境変数と `.env` から実際のDBを特定し、StreamlitとDBを使う他の処理をすべて終了する。DBと同名の `-wal`、`-shm`、`-journal` 付きファイルが残っている場合は単体コピーを中止する。これらを削除せず、SQLiteのバックアップ機能で整合した複製を作るか管理者に確認する。
- **バックアップ**は停止済みで付随ファイルがないDBを、リポジトリ外の新しい非公開ファイルへコピーする。元と複製のサイズ・SHA-256を照合する。論文PDFはDBに含まれないため、別途保全する。ログやDBを公開物に含めない。
- **復元**はアプリを停止し、現行DBを残したままバックアップを別の新規ファイルへコピーする。複製の絶対パスを `DATABASE_PATH` に設定して起動し、件数・レビュー・フォルダ・ノートを確認する。起動時に旧DBの移行が走り得るため原本は直接開かない。元へ戻す場合も停止してから設定を戻す。通常スキャンでは分類済みの同一内容は更新されない。監査済み40件用の保守CLIは一般用の復元手順ではない。

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest
```

2026-12-17にTask30反映前の `8f2b762`の追跡済みソースを一時領域へ展開し、Windows / Python 3.13.0 / pytest 9.2.0で**565 passed**。実DB・実PDF・実際の設定を使わず、テスト用の一時Git参照を用意し、pytestの外部plugin自動読込を無効にして実行した。provider通信はmockを使用し、API Key・モデル取得・実LLM推論は不要。CIはPython 3.12で`pytest`を実行する設定であり、上記の手元での実測とは別である。

## Project Status

現在の`main`は分類とライブラリ閲覧に範囲を絞った、単一利用者向けのアプリ。OCRと複数利用者向け運用は未実装で、抽出結果とAI判断は人間の確認を前提とする。Classifier v2は[計画段階](docs/CLASSIFIER_V2_PLAN.md)であり、完成機能には含めない。

今後は公開可能な画面例の準備、抽出・分類の精度改善、開発用データと分離した新たな評価集合での検証が課題となる。
