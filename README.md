# egov_to_markdown

[e-Gov 法令検索](https://laws.e-gov.go.jp/) の法令ページのURLから、現行の法令をMarkdownファイル（`.md`）に変換します。ブラウザで手軽に使えるGitHub Pages版と、保存先を指定できるコマンドライン版があります。どちらもインターネット接続が必要です。

**[GitHub Pages版を開く](https://hirojie5310.github.io/egov_to_markdown/)**

## GitHub Pages版の使い方

1. [変換ツール](https://hirojie5310.github.io/egov_to_markdown/)を開きます。
2. 「法令ページのURL」に、e-Gov 法令検索で開いた法令のURLを貼り付けます。初めて試すときは「入力例を使う（原子力規制委員会組織令）」を押すと、次のURLが入力されます。

   ```text
   https://laws.e-gov.go.jp/law/424CO0000000230
   ```

3. 「変換してダウンロード」を押します。入力例の場合は `egov_原子力規制委員会組織令.md` がブラウザのダウンロード先に保存されます。

Pythonのインストールは不要です。初回はWebAssembly版のPython実行環境（Pyodide）を読み込むため、少し時間がかかります。変換はブラウザ内で行います。ダウンロードが始まらない場合は、変換完了後に表示される「再ダウンロード」のリンクを押してください。

## コマンドライン版の使い方

### 準備

Python 3.9以上を用意し、[egov_to_markdown.py](https://github.com/hirojie5310/egov_to_markdown/raw/refs/heads/main/egov_to_markdown.py) を保存します。Pythonの標準ライブラリだけで動作するため、追加パッケージは不要です。

### 法令を変換する

スクリプトを保存したフォルダーでターミナルを開き、次のコマンドを実行します。

**Windows（PowerShell）**

```powershell
py egov_to_markdown.py "https://laws.e-gov.go.jp/law/424CO0000000230"
```

**macOS・Linux**

```bash
python3 egov_to_markdown.py "https://laws.e-gov.go.jp/law/424CO0000000230"
```

実行したフォルダーに `egov_原子力規制委員会組織令.md` が作成され、保存先のフルパスが表示されます。

### 保存先とファイル名を指定する

`-o` または `--output` に、ファイル名を含むパスを指定します。以下はWindowsの例です。macOS・Linuxでは `py` を `python3` に置き換えてください。

```powershell
py egov_to_markdown.py "https://laws.e-gov.go.jp/law/424CO0000000230" -o "output/組織令.md"
```

`output` フォルダーがなければ自動で作成します。**コマンドライン版では、保存先に同名ファイルがあると上書きします。** 以前のファイルを残す場合は、別の名前を指定してください。

オプションの一覧は次のコマンドで確認できます。

```powershell
py egov_to_markdown.py --help
```

## 出力形式

両方の版で同じPythonの変換処理を使います。既定のファイル名は `egov_法令名.md`、文字コードはUTF-8です。冒頭には法令名と出典URLを記載し、法令番号と施行日は取得できた場合に表示します。

**出力例（冒頭）**

```markdown
# 原子力規制委員会組織令

- Source: https://laws.e-gov.go.jp/law/424CO0000000230
- Law Number: 平成二十四年政令第二百三十号
- Effective Date: 2025-07-01
```

章や条は見出し、号は箇条書き、表は次のようなMarkdownの表に変換します。

| 官房及び部 | 数 |
| --- | --- |
| 長官官房 | 五 |
| 原子力規制部 | 二 |

## 対応範囲と注意点

- URLは `https://laws.e-gov.go.jp/law/法令ID` の形式で指定してください。時点指定などのクエリ（`?` 以降）には対応していません。クエリを除いて変換すると、現行の条文を取得します。
- 表の先頭行を見出しとして扱います。結合セルは左上にだけ内容を記載し、残りを空欄にします。
- 図や一部の別紙などが省略される場合があります。正確な条文やレイアウトは、出力ファイルの `Source` に記載された原文で確認してください。
