import machine
import network

from lib.wifi_config import KEY, SSID


def do_connect():

    wlan = network.WLAN()
    wlan.active(True)
    if not wlan.isconnected():
        print("connecting to network...")
        wlan.connect(SSID, KEY)
        while not wlan.isconnected():
            machine.idle()

    print("network config:", wlan.ipconfig("addr4"))