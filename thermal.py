# lepton_live.py
import spidev, time, numpy as np, cv2, smbus

# SPI初期化
spi = spidev.SpiDev()
spi.open(0, 0)                 # bus=0, CE0
spi.max_speed_hz = 20000000    # 20MHz
spi.mode = 0

# I2C初期化（必須ではないがFFCなど設定用）
bus = smbus.SMBus(1)
LEPTON_I2C_ADDR = 0x2A

WIDTH, HEIGHT = 80, 60
PKT_SIZE = 164

def read_frame():
    frame = np.zeros((HEIGHT, WIDTH), dtype=np.uint16)
    lines = 0
    while lines < HEIGHT:
        pkt = spi.readbytes(PKT_SIZE)
        if len(pkt) != PKT_SIZE: continue
        pkt_id = (pkt[0] << 8) | pkt[1]
        if (pkt_id & 0x0F00) == 0x0F00:  # discard sync packet
            continue
        line = pkt_id & 0x03FF
        if 0 <= line < HEIGHT:
            data = np.frombuffer(bytearray(pkt[4:]), dtype=">u2")  # big-endian
            if data.size == WIDTH:
                frame[line] = data
                lines += 1
    return frame

def normalize(img):
    i_min, i_max = np.min(img), np.max(img)
    if i_max == i_min: return np.zeros_like(img, dtype=np.uint8)
    return ((img - i_min) * 255.0 / (i_max - i_min)).astype(np.uint8)

print("Press 'q' to quit, 's' to save image")
try:
    while True:
        raw = read_frame()
        vis = normalize(raw)
        vis_color = cv2.applyColorMap(vis, cv2.COLORMAP_INFERNO)
        cv2.imshow("FLIR Lepton 1.6 (80x60)", vis_color)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            cv2.imwrite("lepton_capture.png", vis_color)
            print("Saved lepton_capture.png")
        time.sleep(0.01)
except KeyboardInterrupt:
    pass
finally:
    spi.close()
    cv2.destroyAllWindows()

