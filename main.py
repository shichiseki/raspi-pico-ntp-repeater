import utime
from machine import PWM, Pin
from micropython import alloc_emergency_exception_buf, const

import lib.network_user as net
import lib.ntp_user as ntp

PULSE_FREQ = 40 * 1000  # パルス周波数 40kHz
PWM_PIN = 28
ON_DUTY_U16 = 0xFFFF // 2  # duty 50％

# pwm ON時間(us) 添え字はタイムコードと一致 0: 0パルス時間, 1: 1パルス時間 2: マーカーパルス時間
PWM_ON_US = (800_000, 500_000, 200_000)

time_code_list = [0] * 60


class LocalTime:
    YEAR = const(0)
    MONTH = const(1)
    DAY = const(2)
    HOUR = const(3)
    MINUTE = const(4)
    SECOND = const(5)
    DAYOFWEEK = const(6)
    TOTAL_DAY = const(7)


def set_time_code(target_time: tuple):
    year, month, day, hour, minute, second, dayofweek, total_day = target_time

    # s = time.ticks_us()
    # マーカー
    time_code_list[0] = 2

    # 分(十の位)
    time_code_list[1] = ((minute // 10) & 0b0100) >> 2
    time_code_list[2] = ((minute // 10) & 0b0010) >> 1
    time_code_list[3] = ((minute // 10) & 0b0001) >> 0

    time_code_list[4] = 0  # 0固定(十の位と一の位の区切り)

    # 分(一の位)
    time_code_list[5] = ((minute % 10) & 0b1000) >> 3
    time_code_list[6] = ((minute % 10) & 0b0100) >> 2
    time_code_list[7] = ((minute % 10) & 0b0010) >> 1
    time_code_list[8] = ((minute % 10) & 0b0001) >> 0

    # ポジションマーカー1(P1)
    time_code_list[9] = 2

    # 時間(十の位)
    time_code_list[10] = 0  # 固定(80の重みは常に0)
    time_code_list[11] = 0  # 固定(40の重みは常に0)
    time_code_list[12] = ((hour // 10) & 0b0010) >> 1
    time_code_list[13] = ((hour // 10) & 0b0001) >> 0

    time_code_list[14] = 0  # 0固定(十の位と一の位の区切り)

    # 時間(一の位)
    time_code_list[15] = ((hour % 10) & 0b1000) >> 3
    time_code_list[16] = ((hour % 10) & 0b0100) >> 2
    time_code_list[17] = ((hour % 10) & 0b0010) >> 1
    time_code_list[18] = ((hour % 10) & 0b0001) >> 0

    # ポジションマーカー2(P2)
    time_code_list[19] = 2

    # 1月1日からの通算日(百の位)
    time_code_list[20] = 0  # 0固定(800の重みは常に0)
    time_code_list[21] = 0  # 0固定(400の重みは常に0)
    time_code_list[22] = ((total_day // 100) & 0b0010) >> 1
    time_code_list[23] = ((total_day // 100) & 0b0001) >> 0

    time_code_list[24] = 0  # 0固定(百の位と十の位の区切り

    # 1月1日からの通算日(十の位)
    time_code_list[25] = (((total_day % 100) // 10) & 0b1000) >> 3
    time_code_list[26] = (((total_day % 100) // 10) & 0b0100) >> 2
    time_code_list[27] = (((total_day % 100) // 10) & 0b0010) >> 1
    time_code_list[28] = (((total_day % 100) // 10) & 0b0001) >> 0

    # ポジションマーカー3(P3)
    time_code_list[29] = 2

    # 1月1日からの通算日(一の位)
    time_code_list[30] = ((total_day % 10) & 0b1000) >> 3
    time_code_list[31] = ((total_day % 10) & 0b0100) >> 2
    time_code_list[32] = ((total_day % 10) & 0b0010) >> 1
    time_code_list[33] = ((total_day % 10) & 0b0001) >> 0

    time_code_list[34] = 0  # 0固定(パリティとの区切り)
    time_code_list[35] = 0  # 0固定(パリティとの区切り)

    # パリティ
    time_code_list[36] = (sum(time_code_list[10:14]) + sum(time_code_list[15:19])) % 2  # PA1：時間の偶数パリティ
    time_code_list[37] = (sum(time_code_list[1:4]) + sum(time_code_list[5:9])) % 2  # PA2: 分の偶数パリティ

    # 予備ビット
    time_code_list[38] = 0  # 0固定

    # ポジションマーカー(P4)
    time_code_list[39] = 2

    # 予備ビット
    time_code_list[40] = 0  # 0固定

    # 年(西暦下二桁) (十の位)
    time_code_list[41] = (((year % 100) // 10) & 0b1000) >> 3
    time_code_list[42] = (((year % 100) // 10) & 0b0100) >> 2
    time_code_list[43] = (((year % 100) // 10) & 0b0010) >> 1
    time_code_list[44] = (((year % 100) // 10) & 0b0001) >> 0

    # 年(西暦下二桁) (一の位)
    time_code_list[45] = ((year % 10) & 0b1000) >> 3
    time_code_list[46] = ((year % 10) & 0b0100) >> 2
    time_code_list[47] = ((year % 10) & 0b0010) >> 1
    time_code_list[48] = ((year % 10) & 0b0001) >> 0

    # ポジションマーカー(P5)
    time_code_list[49] = 2

    if minute == 15 or minute == 45:
        time_code_list[50] = 0
        time_code_list[51] = 0
        time_code_list[52] = 0

    else:
        # 曜日
        time_code_list[50] = (((dayofweek + 1) % 7) & 0b0100) >> 2
        time_code_list[51] = (((dayofweek + 1) % 7) & 0b0010) >> 1
        time_code_list[52] = (((dayofweek + 1) % 7) & 0b0001) >> 0

    # うるう秒
    time_code_list[53] = 0  # 一旦0固定(うるう秒なし)
    time_code_list[54] = 0  # 一旦0固定(うるう秒なし)

    # 0固定
    time_code_list[55] = 0
    time_code_list[56] = 0
    time_code_list[57] = 0
    time_code_list[58] = 0

    # ポジションマーカー(P0)
    time_code_list[59] = 2

    # for i, code in enumerate(time_code_list):
    #     print(i, code)

    return second


def wait_until(t):

    # 引数時間までの差が2秒(2000ms)以上の時は1msずつ待つ
    # 処理時間を考慮(1msずつ待って現在時刻との差を1msずつ確認)
    while utime.ticks_diff(t, utime.ticks_us()) > 2_000:
        utime.sleep_ms(1)

    while utime.ticks_diff(t, utime.ticks_us()) > 0:
        pass


def main():
    # インジケーターLED
    led = Pin("LED", Pin.OUT)
    led.on()

    # 電波送信PWM
    pwm = PWM(PWM_PIN, freq=PULSE_FREQ, duty_u16=0)

    # ネット接続
    net.do_connect()

    # 初回時刻同期は成功するまでやる
    while True:
        try:
            edge, edge_jst_sec = ntp.sync()
        except Exception:
            pass
        else:
            break

    led.off()

    while True:
        set_time_code(utime.localtime(edge_jst_sec))  # 次に秒部分が0になる時刻のタイムコードを作成

        for code in time_code_list:
            wait_until(edge)  # (初回)作成したタイムコードになるまで待つ (次回以降)次の秒が変わるまでまつ
            pwm.duty_u16(ON_DUTY_U16)
            led.on()
            wait_until(utime.ticks_add(edge, PWM_ON_US[code]))  # タイムコードに対応した時間待つ(PWM出力する)
            pwm.duty_u16(0)
            led.off()
            edge = utime.ticks_add(edge, 1_000_000)  # edge更新 (次にPWM ONタイミングを更新)

        edge_jst_sec += 60  # 1分間分のデータ送信し終わったので、時刻更新

        # 分部分が0のとき(1時間毎)にntp時刻同期
        # 同期失敗したら何もしない
        if utime.localtime(edge_jst_sec)[LocalTime.MINUTE] == 0:
            try:
                edge, edge_jst_sec = ntp.sync()
            except OSError:
                pass


if __name__ == "__main__":
    alloc_emergency_exception_buf(100)
    main()
