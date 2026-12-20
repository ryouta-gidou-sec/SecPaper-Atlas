# Local LLM Setup

## v0.1.1で使用した構成

SecPaper Atlasのデフォルトproviderは`local`。v0.1.1の8論文の評価では、Ollama `0.35.0`と`qwen3:4b`（Q4_K_M）を使用した。これは評価時の記録であり、最新版の指定や他環境での性能保証ではない。結果と限界は[Evaluation Results](EVALUATION_RESULTS.md)を参照。

## Windows / PowerShell

1. [公式Windows版Ollama](https://ollama.com/download/windows)をインストールする。導入条件は[Windows documentation](https://docs.ollama.com/windows)を参照。アプリ自身はOllamaの導入やモデル取得を行わない。
2. タスクトレイからOllamaを終了する。Windowsのユーザー環境変数に`OLLAMA_NO_CLOUD=1`、`OLLAMA_HOST=127.0.0.1:11434`を設定し、スタートメニューからOllamaを起動する。[公式FAQ](https://docs.ollama.com/faq#setting-environment-variables-on-windows)に設定手順がある。cloud無効化後はOllamaログの`Ollama cloud disabled: true`で確認できる。
3. 新しいPowerShellでモデルを明示的に取得し、インストール済み一覧を確認する。

   ```powershell
   ollama pull qwen3:4b
   ollama list
   ```

4. プロジェクトのルートで、`.env.example`から未作成の`.env`を用意する。既存の私的設定を上書きしない。

   ```powershell
   if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
   ```

5. `.env`の分類設定を確認する。

   ```dotenv
   CLASSIFIER_PROVIDER=local
   LOCAL_LLM_MODEL=qwen3:4b
   LOCAL_LLM_BASE_URL=http://127.0.0.1:11434
   LOCAL_LLM_TIMEOUT=180
   LOCAL_LLM_VALIDATION_RETRIES=1
   ```

6. Python環境と依存関係を[READMEのSetup](../README.md#setup)に従って用意し、ルートから起動する。

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

プロジェクトのルートから起動すると `.streamlit/config.toml` が読み込まれ、通常は `127.0.0.1` のみで待ち受け、利用統計は無効になる。Ollamaサーバーの待受設定は別に必要。起動環境の変数は `.env` より優先される。設定を変更したらアプリを停止して新しい環境から再起動し、スキャンの前に表示された分類先・モデルを確認する。OpenAIモードでキーがある場合は、API送信を許可するチェックが必要。`OPENAI_BASE_URL` の警告があれば実際の宛先も確認する。[送信項目とDBの保全手順](../README.md#setup)も参照。

モデル名にコード上のデフォルトはない。使用するインストール済みモデルを明示する。処理時間や必要なメモリはモデル・CPU/GPU・入力長・他のアプリに依存する。Ollamaを使わずに既存ライブラリを閲覧する場合はモデル取得を省略できる。`LOCAL_LLM_MODEL`を環境変数と`.env`の両方で未設定にすると、スキャン時には分類器の設定エラーが表示され、品質条件を満たす抽出結果は`pending`となる。

## Classification contract

Ollama `/api/chat`へ共通JSON Schemaを渡し、JSONをPydanticで厳密に検証する。`qwen3:4b`の呼出しは`think=false`、`temperature=0`、`num_ctx=8192`、`num_predict=1024`を使用する。構造の検証は意味的な分類精度を保証しない。

不正なJSON/schemaでは`LOCAL_LLM_VALIDATION_RETRIES`の設定に応じて0回または最大1回だけ再生成する。既定値は1回。接続・timeout・未取得モデル・HTTPエラーはその処理内で再試行しない。ローカルmodeからOpenAIへ自動的に切り替えない。

## Privacy boundary

論文入力は信頼するローカルOllamaへだけ送信する。アプリはHTTP loopback以外のendpoint、URL内のcredentials・path・query・fragment、redirect、cloud model参照を拒否し、proxy設定を使用せず、入力送信前に`/api/show`でインストール済みモデルのメタデータを確認する。接続先のローカルサーバー自体を信頼できることが前提であり、他のプロセスの動作までは制御しない。

`OLLAMA_NO_CLOUD=1`はOllamaサーバー側の設定。[公式FAQ](https://docs.ollama.com/faq)のcloud機能の無効化手順に従って変更後に再起動する。アプリの`.env`へ書くだけでは起動済みサーバーを変更できない。ソフトウェア導入・モデル取得・更新は別途ネットワークを使用する。

## Troubleshooting

- **pending:** `CLASSIFIER_PROVIDER`と`LOCAL_LLM_MODEL`の設定を確認する。
- **Connection error:** Ollamaが起動し、設定したloopback endpointで待ち受けているか確認する。
- **Model not installed:** `ollama list`と`.env`のモデル名を照合する。取得は上記のコマンドで利用者が行う。
- **Timeout:** 実行環境を確認し、必要なら`LOCAL_LLM_TIMEOUT`を1〜600秒の範囲で調整する。既定値は180秒。
- **failed:** 接続・モデル・応答検証の失敗などで分類できなかった状態。表示された診断を確認し、原因を解消して再スキャンする。
- **needs_review:** タイトル・Abstractまたは代用excerptの抽出品質に問題があるため、LLM送信前に保留された状態。

再スキャンはpending / failed / needs_reviewを再試行する。分類済みhashはスキップし、元PDF・既存のHuman Review値・過去のAI分類履歴を保持する。
