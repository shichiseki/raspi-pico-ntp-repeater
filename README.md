# raspi-pico-ntp-repeater

Raspberry Pi Pico W で NTP から取得した時刻を JJY 形式の標準電波（40kHz）として送信し、
手元の電波時計を合わせるための MicroPython プログラムです。

## 動作の概要

- 起動時に Wi-Fi に接続し、NTP サーバー（`ntp.nict.jp`）から時刻を取得します。
  - NTP の小数部（秒未満）まで使い、通信の往復時間（RTT）の半分で補正します。
- 次の分の頭から、JJY のタイムコード（1分 = 60ビット）を GP28 の PWM（40kHz）で送信します。
  - 各秒の区切りは `ticks_us` 上の絶対時刻で決めているので、処理時間による誤差がたまりません。
- 毎時0分に NTP で再同期します。失敗した場合は、そのまま送信を続けます。
- オンボード LED は、起動して同期が終わるまで点灯し、その後は送信パルスに合わせて点滅します。

## 必要なもの

- Raspberry Pi Pico W（MicroPython ファームウェアを書き込み済み）
- GP28 に接続する送信用アンテナ（コイルなど）
- PC 側: Python と [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html)

> [!CAUTION]
> 標準電波と同じ周波数の電波を出すため、送信出力は電波法の「微弱無線局」の範囲に収めてください。
> 電波時計のすぐ近くで受信できる程度の、ごく弱い出力で使うことを想定しています。

## セットアップ

### 1. Wi-Fi 接続情報を作成

`lib/wifi_config.py` は Git の管理対象外です。ひな形をコピーして、自分の環境の値に書き換えてください。

```powershell
Copy-Item lib/wifi_config_example.py lib/wifi_config.py
```

```python
# lib/wifi_config.py
SSID = "your-ssid"
KEY = "your-password"
```

### 2. mpremote をインストール

```powershell
pip install mpremote
```

### 3. （開発する場合）MicroPython の型スタブをインストール

エディタの補完や型チェック（pyright / basedpyright）用です。`typings/` も Git の管理対象外です。

```powershell
pip install -U micropython-rp2-rpi_pico_w-stubs --target typings --no-user
```

## 実行方法

### PC のファイルをマウントして実行（開発中）

Pico のフラッシュには書き込まずに、PC 上のファイルをそのまま実行します。
ターミナルを閉じる（`Ctrl+C` で止める）と実行も止まります。

```powershell
mpremote mount . run main.py
```

### Pico に書き込む（運用）

書き込んだ後は、電源を入れるだけで自動的に起動します。

```powershell
mpremote fs cp -r lib : + fs cp main.py : + reset
```

書き込まれたファイルの確認:

```powershell
mpremote fs ls : + fs ls :lib
```

## ファイル構成

```
main.py                   JJY タイムコードの作成と送信
lib/
  network_user.py         Wi-Fi 接続
  ntp_user.py             NTP による時刻取得（小数部・RTT 補正あり）
  wifi_config_example.py  Wi-Fi 接続情報のひな形
  wifi_config.py          Wi-Fi 接続情報（各自作成・Git 管理外）
pyrightconfig.json        型チェックの設定
ruff.toml                 フォーマッタ / リンタの設定
.zed/                     Zed エディタの設定とタスク（mount 実行・書き込み）
```

## 開発環境（Zed）

`.zed/` に設定が入っています。

- 型チェック: basedpyright（`pyrightconfig.json`、スタブは `typings/`）
- フォーマット: Ruff（保存時に自動整形・import 並び替え）
- タスク: コマンドパレットの `task: spawn` から次のタスクを実行できます。
  - `Pico: run (mount)`: mount して実行
  - `Pico: deploy`: Pico に書き込み
  - `Pico: ls`: Pico 上のファイル一覧

## ライセンス

[LICENSE](LICENSE) を参照してください。
