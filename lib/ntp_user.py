import socket
import struct

import utime

# 型チェック
TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

NTP_UDP_PORT = 123  # NTP通信UDPポート
NTP_REQ_PACKET_BYTE_SIZE = NTP_RES_PACKET_BYTE_SIZE = 48  # NTP送信/受信のパケットバイトサイズ
NTP_DELTA = 2208988800  # UNIX秒変換用定数

JST_US = 9 * 3600 * 1_000_000  # 日本時間us

LI = 0b00  # LIフィールド (0b00 = うるう秒予告なし)
VN = 0b100  # VNフィールド (0b100 = NTPバージョン4)
MODE = 0b011  # Modeフィールド (0b011 = クライアント)


def ntp_time_us(host="ntp.nict.jp") -> tuple[Any, Any]:
    q = bytearray(NTP_REQ_PACKET_BYTE_SIZE)
    q[0] = (LI << 6) | (VN << 3) | MODE  # 各フィールドを1byte目に入れる(残りは0)

    addr = socket.getaddrinfo(host, NTP_UDP_PORT)[0][-1]  # ntpサーバーのIPアドレスとポートのタプルを取得
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # IPv4でUDPのソケット
    s.settimeout(1.00)

    try:
        t0 = utime.ticks_us()
        s.sendto(q, addr)
        res = s.recv(NTP_RES_PACKET_BYTE_SIZE)
        t1 = utime.ticks_us()

    finally:
        s.close()

    # 受信データの後ろ8Byteが時間データ (4Byte 秒, 4Byte 小数部)
    # !II !；ビッグエンディアン, I：uint
    sec, dec_part = struct.unpack("!II", res[40:48])

    # 整数部と小数部をマイクロ秒にして結合(小数部は4Byteなので32bitシフト)
    us = (sec - NTP_DELTA) * 1_000_000 + ((dec_part * 1_000_000) >> 32)

    return us + utime.ticks_diff(t1, t0) // 2, t1  # RTT / 2の補正


def sync():
    now_us, ref = ntp_time_us()  # 小数部を含んだ現在UNIX時間を取得

    to_next = 60_000_000 - now_us % 60_000_000  # 次の0秒までの時間 (ex xx時3分2秒の時は 60_000_000 - 2_000_000 = 58秒)
    edge = utime.ticks_add(ref, to_next)  # 次に秒部分が0になる時間

    # 一旦秒切り捨てして+60することでJSTでの次の秒部分が0になる時間を計算
    jst_us = now_us + JST_US
    edge_jst_sec = jst_us // 1_000_000 // 60  # 分に直す
    edge_jst_sec *= 60  # 60掛けて秒に直す(秒切り捨て)
    edge_jst_sec += 60  # +60して次の秒部分が0になる秒数を産出

    return edge, edge_jst_sec
