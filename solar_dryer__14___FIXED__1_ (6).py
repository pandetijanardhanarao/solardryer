"""
solar_dryer.py  –  RCEE Solar Dryer v8.0.7 | Raspberry Pi 4 | Production Grade
===============================================================================================

PATCH CHANGELOG v8.0.7:
    FIX-CACHE-01  [HIGH]    Cache-Control: no-store added to all JSON API responses
                            (/latest, /chart_data, /alerts, /sessions).
                            Desktop Chrome aggressively caches GET requests;
                            without this header the dashboard appears frozen and
                            requires a manual page refresh to see updated data.
    FIX-CACHE-02  [HIGH]    visibilitychange event listener added. Desktop browsers
                            throttle setInterval to ~1/min in background tabs.
                            When the user switches back, an immediate poll(),
                            refreshChartData(), refreshAlerts() and refreshSessions()
                            fires so the dashboard is current instantly.

PATCH CHANGELOG v8.0.6:
    FEAT-LCD-01  [FEATURE]  16×2 I2C LCD display support added.
                            Library: RPLCD  (pip install RPLCD)
                            Default I2C address: 0x27 (set LCD_I2C_ADDR env var to override,
                            e.g. export LCD_I2C_ADDR=0x3F for some backpacks).
                            LCD shares I2C bus 1 with the AS7263 NIR sensor.
    FEAT-LCD-02  [FEATURE]  lcd_loop() background thread added. Rotates between
                            3 screens every LCD_ROTATE_SECS (default 4s):
                              Screen 0 — Temp, Humidity, Food, Status
                              Screen 1 — Moisture, Target, Heater/Fan state
                              Screen 2 — ETA, Progress, Mode
    FEAT-LCD-03  [FEATURE]  LCD turns off backlight and shows "HALTED" on
                            drying stop and on clean shutdown.
    FEAT-LCD-04  [FEATURE]  If LCD is unavailable (not connected or library
                            missing) the system continues normally — LCD is
                            fully optional and fails silently with a log warning.
    FEAT-LCD-05  [FEATURE]  LCD_I2C_ADDR, LCD_I2C_BUS, LCD_ROTATE_SECS
                            configurable via environment variables.

INSTALL LCD LIBRARY:
    pip install RPLCD

PATCH CHANGELOG v8.0.5:
    FEAT-01  [FEATURE]  Humidity-based fan control removed entirely.
                        Fan and heater now controlled by dual-band temperature
                        thresholds only. Each food profile defines four temps:
                          heater_on  — turn heater ON below this
                          heater_off — turn heater OFF at or above this
                          fan_on     — turn fan ON at or above this
                          fan_off    — turn fan OFF at or below this
                        Heater handles the bottom band; fan handles the top band.
                        Mutual exclusion is naturally guaranteed by the gap
                        between heater_off and fan_on.
    FEAT-02  [FEATURE]  FOOD_PROFILES updated with new dual-band thresholds:
                          Grapes / Anjeera : 45–55°C operating zone
                                            heater_on=45, heater_off=50
                                            fan_on=60, fan_off=55
                          Moringa / Mint   : 35–45°C operating zone
                                            heater_on=35, heater_off=40
                                            fan_on=50, fan_off=45
                        ideal_temp, ideal_humidity, and hysteresis fields removed.
    FEAT-03  [FEATURE]  Overheat safety threshold updated to fan_on+10
                        (e.g. 70°C for Grapes, 60°C for Moringa/Mint).
    FEAT-04  [FEATURE]  Food card UI updated to show heater/fan threshold bands
                        instead of ideal_temp/ideal_humidity.
    FEAT-05  [FEATURE]  Dashboard info bar, summary box, and voice alert
                        thresholds updated to use new profile fields.

PATCH CHANGELOG v8.0.4:
    FIX-NIR-SIM-01  [HIGH]   NIR simulation replaced with None when sensor absent;
                             charts show gaps instead of fake data
    FIX-NIR-SIM-02  [HIGH]   _fire_alert warning fires (max once/hour) when no
                             NIR hardware is detected
    FIX-NIR-SIM-03  [MEDIUM] NIR health pill changed from amber 'SIM' to red
                             'NO SENSOR' with fault border; JS applyState() updated
                             to keep pill red on every live poll

PATCH CHANGELOG v8.0.3:
    FIX-NEW-BUG-01  [CRITICAL] Double shutdown() on SIGTERM fixed with
                               _shutdown_done guard + os._exit(0)
    FIX-NEW-BUG-02  [HIGH]     CSP corrected: cdn.jsdelivr.net added for
                               Chart.js; cdnjs added to style-src for FA CSS
    FIX-NEW-BUG-03  [HIGH]     _last_usage_tick reset in start_drying()
    FIX-NEW-BUG-04  [HIGH]     AS7263 read_channels() raises TimeoutError on
                               data_ready timeout; stale data never returned
    FIX-NEW-BUG-05  [MEDIUM]   _try_usb_camera() releases old V4L2 handle
                               before reassigning _usb_cap
    FIX-NEW-BUG-06  [MEDIUM]   Video client cap (MAX_VIDEO_CLIENTS=3);
                               Waitress threads raised to 16
    FIX-NEW-BUG-07  [MEDIUM]   _nir_read_count increment moved inside _nir_lock
    FIX-NEW-BUG-08  [LOW]      Version strings updated to v8.0.3 in all 3 places
    FIX-NEW-BUG-09  [LOW]      _voicedAbnormal reset in startDrying/stopDrying
    FIX-NEW-BUG-10  [LOW]      CSP font-src + style-src include cdnjs for FA
                               webfonts (merged into FIX-NEW-BUG-02)

PATCH CHANGELOG v8.0.2:
    FIX-BUG-01  [CRITICAL] _last_relay_toggle now protected by single _lock (removed _relay_lock)
    FIX-BUG-02  [CRITICAL] GPIO calls moved OUTSIDE _lock in climate_loop and control_device
    FIX-BUG-03  [CRITICAL] SIGTERM/SIGHUP signal handlers added; relays cut before shutdown
    FIX-BUG-04  [CRITICAL] _load_model TOCTOU fixed with _model_load_lock; slot reserved atomically
    FIX-BUG-05  [HIGH]     NIR EMA coefficients corrected: 0.7*history + 0.3*raw (was inverted)
    FIX-BUG-06  [HIGH]     _fire_alert no longer called while _lock is held in climate_loop
    FIX-BUG-07  [HIGH]     stop_drying now resets nir_initial/rate/remaining/completed/elapsed
    FIX-BUG-08  [HIGH]     NIR warm-up: raw_m assigned for first 3 reads; only EMA deferred
    FIX-BUG-09  [HIGH]     /status consolidated to single _lock acquisition (no TOCTOU window)
    FIX-BUG-10  [MEDIUM]   Production WSGI: Waitress used when available; Flask dev as fallback
    FIX-BUG-11  [MEDIUM]   Removed time.sleep(RELAY_SETTLE_SECS) from set_mode and select_food
    FIX-BUG-12  [MEDIUM]   sessions.json write protected by _sessions_lock; atomic os.replace()
    FIX-BUG-13  [MEDIUM]   DHT simulation uses time.monotonic() (was time.time(); NTP-jump safe)
    FIX-BUG-14  [MEDIUM]   Content-Security-Policy header added to _security_headers
    FIX-BUG-15  [MEDIUM]   SESSION_COOKIE_SECURE=False risk documented; deploy note added
    FIX-BUG-16  [LOW]      moisture_percent() raises ValueError on incomplete NIR channel dict
    FIX-BUG-17  [LOW]      YOLO results loop merged: single pass for detection + annotation
    FIX-BUG-18  [LOW]      _valid_csrf() returns False on empty token or missing session token
    FIX-BUG-19  [LOW]      /status public access controlled by ALLOW_PUBLIC_STATUS env var
    FIX-BUG-20  [LOW]      Voice flags _voicedHighTemp/_voicedNoProduct reset in start/stopDrying

PREVIOUS PATCHES (v8.0.1):
    PATCH-1  Overheat safety now always runs, not gated by relay cooldown
    PATCH-2  GPIO never called while holding _lock (partial - completed in BUG-02 above)
    PATCH-3  Temp credentials printed to console only, never to log file
    PATCH-4  Speech queue cleared on drying halt
    PATCH-5  Summary box resets properly when drying stops
    PATCH-6  Moisture target chart line length kept in sync
    PATCH-7  NIR EMA filter only on hardware reads, not simulation
    PATCH-8  _alert_dedup pruned to prevent unbounded memory growth

HARDWARE PINS (BCM GPIO):
    DHT11 Temperature/Humidity  ── GPIO 4
    Heater Relay                ── GPIO 21
    Fan Relay                   ── GPIO 20
    AS7263 NIR Sensor           ── I2C Bus 1 (SDA=GPIO 2, SCL=GPIO 3), Addr 0x49
    16x2 LCD (I2C backpack)     ── I2C Bus 1 (SDA=GPIO 2, SCL=GPIO 3), Addr 0x27
    USB Camera                  ── /dev/video0 (cv2.VideoCapture)

INSTALL:
    sudo apt-get update && sudo apt-get install -y python3-pip libopencv-dev
    pip3 install flask waitress opencv-python-headless ultralytics \
                 adafruit-circuitpython-dht RPi.GPIO smbus2 psutil RPLCD

REQUIRED ENVIRONMENT VARIABLES:
    export APP_USER="admin"
    export APP_PASS="YourSecurePassword123"
    export SERVER_PORT=5000          # optional, default 5000
    export ALLOW_PUBLIC_STATUS=false # optional, default false (BUG-19)

RUN:
    python3 solar_dryer.py
"""

import csv, functools, glob, json, logging, os, secrets, signal, struct, sys  # ── FIX BUG-03 [CRITICAL]: added signal, sys for SIGTERM handler
import threading, time, uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta
from pathlib import Path
from time import sleep
import gc
import numpy as np
import cv2
from flask import (Flask, Response, jsonify, redirect,
                   render_template_string, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

# ─────────────────────────────────────────────────────────────────────────────
# PATHS & LOGGING
# ─────────────────────────────────────────────────────────────────────────────
BASE_DIR      = Path(__file__).resolve().parent
LOG_FILE      = BASE_DIR / "app.log"
CSV_FILE      = BASE_DIR / "data_log.csv"
SESSIONS_FILE = BASE_DIR / "sessions.json"
ALERT_FILE    = BASE_DIR / "alerts.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(threadName)s - %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE)), logging.StreamHandler()],
)
log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION  [PATCH-3: credentials never logged to file]
# ─────────────────────────────────────────────────────────────────────────────
SERVER_PORT   = int(os.getenv("SERVER_PORT", 5000))
# ── FIX BUG-19 [LOW]: ALLOW_PUBLIC_STATUS controls unauthenticated /status access ──
ALLOW_PUBLIC_STATUS = os.getenv("ALLOW_PUBLIC_STATUS", "false").lower() == "true"
# ── FIX BUG-10 [MEDIUM]: prefer Waitress production WSGI over Flask dev server ──
try:
    from waitress import serve as _waitress_serve
    _WAITRESS_AVAILABLE = True
except ImportError:
    _waitress_serve = None
    _WAITRESS_AVAILABLE = False
    log.warning("waitress not installed; falling back to Flask dev server. pip install waitress")
_APP_USER_ENV = os.getenv("APP_USER")
_APP_PASS_ENV = os.getenv("APP_PASS")

if not _APP_USER_ENV or not _APP_PASS_ENV:
    log.critical("SECURITY: APP_USER or APP_PASS env vars NOT SET.")
    AUTH_USERNAME = "admin_" + secrets.token_hex(4)
    _raw_pass     = secrets.token_hex(16)
    AUTH_PASSWORD_HASH = generate_password_hash(_raw_pass)
    # PATCH-3: Print to console ONLY — never to log file
    print(f"\n{'='*55}", flush=True)
    print(f"  *** TEMPORARY CREDENTIALS (console only) ***", flush=True)
    print(f"  Username : {AUTH_USERNAME}", flush=True)
    print(f"  Password : {_raw_pass}", flush=True)
    print(f"  Set APP_USER and APP_PASS to remove this warning.", flush=True)
    print(f"{'='*55}\n", flush=True)
    del _raw_pass
else:
    AUTH_USERNAME      = _APP_USER_ENV.strip()
    AUTH_PASSWORD_HASH = generate_password_hash(_APP_PASS_ENV.strip())

# Viewer (read-only) password — set via env or default
VIEWER_PASSWORD = os.getenv("VIEWER_PASSWORD", "viewer123")

# GPIO Pins (BCM)
SENSOR_PIN, HEATER_PIN, FAN_PIN = 4, 21, 20

# Climate Loop
CLIMATE_INTERVAL     = 3.0
DHT_FAIL_THRESHOLD   = 3
SENSOR_TIMEOUT_SECS  = 60
RELAY_SETTLE_SECS    = 0.30
RELAY_COOLDOWN_SECS  = 3.0

# NIR Sensor
NIR_I2C_BUS, NIR_I2C_ADDR = 1, 0x49
NIR_READ_INTERVAL    = 10.0
NIR_PREDICT_INTERVAL = 1800

# AI / Camera
MODEL_PATH            = BASE_DIR / "best.pt"
_RAM_RESULT_DIR       = Path("/dev/shm/dryer_results")
RESULT_FOLDER         = _RAM_RESULT_DIR if _RAM_RESULT_DIR.parent.exists() else BASE_DIR / "results"
DETECTION_INTERVAL    = 30
DETECTION_MIN_GAP     = 5
INFER_SIZE            = 416
CONF_THRESHOLD        = 0.25
CAMERA_RETRY_COUNT    = 3
CAMERA_RETRY_DELAY    = 5
MAX_RESULT_IMAGES     = 20
AI_FAIL_THRESHOLD     = 5
MODEL_RELOAD_BACKOFF  = 30

# ── FIX NEW-BUG-06 [MEDIUM]: max concurrent MJPEG video clients to prevent thread exhaustion ──
MAX_VIDEO_CLIENTS     = 3

# ── FEAT-LCD-01 [v8.0.6]: 16x2 I2C LCD configuration ──
LCD_I2C_BUS      = int(os.getenv("LCD_I2C_BUS",  "1"))
LCD_I2C_ADDR     = int(os.getenv("LCD_I2C_ADDR", "0x27"), 16)
LCD_COLS         = 16
LCD_ROWS         = 2
LCD_ROTATE_SECS  = int(os.getenv("LCD_ROTATE_SECS", "4"))  # seconds per screen

# CSV / Security
CSV_LOG_INTERVAL     = 30
CHART_BUFFER_SIZE    = 200
RATE_LIMIT_MAX       = 15
RATE_LIMIT_WINDOW    = 60
LOGIN_RATE_MAX       = 5
LOGIN_RATE_WINDOW    = 60
RATE_STORE_IP_CAP    = 500

COLORS = [
    (0,255,127),(255,105,180),(30,144,255),(255,215,0),(0,255,255),
    (255,69,0),(148,103,189),(127,255,0),(255,20,147),(0,191,255),
]
for _d in (RESULT_FOLDER,): _d.mkdir(exist_ok=True)

# ─────────────────────────────────────────────────────────────────────────────
# FOOD PROFILES
# ─────────────────────────────────────────────────────────────────────────────
# ── FEAT-01/02 [v8.0.5]: dual-band temperature thresholds replace ideal_temp/ideal_humidity/hysteresis.
#    heater_on  → heater turns ON  when temp BELOW this value
#    heater_off → heater turns OFF when temp AT OR ABOVE this value
#    fan_on     → fan turns ON  when temp AT OR ABOVE this value
#    fan_off    → fan turns OFF when temp AT OR BELOW this value
#    Gap between heater_off and fan_on is the passive operating zone (no device active).
FOOD_PROFILES = {
    "anjeera": {
        "heater_on":45,"heater_off":50,"fan_on":60,"fan_off":55,
        "target_moisture":15,"emoji":"🌿","color":"#a8e6cf","desc":"Dried Fig",
        "zone":"45–55°C",
    },
    "mint": {
        "heater_on":35,"heater_off":40,"fan_on":50,"fan_off":45,
        "target_moisture":10,"emoji":"🌱","color":"#88d8b0","desc":"Dried Herb",
        "zone":"35–45°C",
    },
    "grapes": {
        "heater_on":45,"heater_off":50,"fan_on":60,"fan_off":55,
        "target_moisture":20,"emoji":"🍇","color":"#c39bd3","desc":"Raisins",
        "zone":"45–55°C",
    },
    "moringa": {
        "heater_on":35,"heater_off":40,"fan_on":50,"fan_off":45,
        "target_moisture":12,"emoji":"🌾","color":"#82e0aa","desc":"Drumstick Leaf",
        "zone":"35–45°C",
    },
}
DEFAULT_FOOD = "grapes"

# ─────────────────────────────────────────────────────────────────────────────
# THREAD PRIMITIVES
# ─────────────────────────────────────────────────────────────────────────────
_lock             = threading.Lock()
# ── FIX BUG-01 [CRITICAL]: _relay_lock REMOVED; _last_relay_toggle now protected solely by _lock ──
_rate_lock        = threading.Lock()
_csv_lock         = threading.Lock()
_alert_lock       = threading.Lock()
_boxes_lock       = threading.Lock()
_chart_lock       = threading.Lock()
_nir_lock         = threading.Lock()
_sim_lock         = threading.Lock()
_cam_lock         = threading.Lock()
# ── FIX BUG-04 [CRITICAL]: dedicated mutex so only one thread loads the YOLO model at a time ──
_model_load_lock  = threading.Lock()
# ── FIX BUG-12 [MEDIUM]: dedicated lock for sessions.json read-modify-write ──
_sessions_lock    = threading.Lock()
# ── FIX NEW-BUG-06 [MEDIUM]: lock protecting _video_clients counter ──
_video_clients_lock = threading.Lock()
_stop_event       = threading.Event()
_detect_now_event = threading.Event()

_last_relay_toggle   : float = 0.0
_rate_store          : dict  = defaultdict(list)
_login_rate_store    : dict  = defaultdict(list)
_last_model_reload   : float = 0.0
_ai_fail_count       : int   = 0
_dht_fail_streak     : int   = 0
_last_valid_temp     : float = None
_last_valid_humidity : float = None
_last_valid_time     : float = 0.0
_prev_nir_moisture   : float = None
_nir_read_count      : int   = 0
# ── FIX NEW-BUG-01 [CRITICAL]: guard prevents double shutdown() call on SIGTERM ──
_shutdown_done       : bool  = False
# ── FIX NEW-BUG-06 [MEDIUM]: counter tracks active MJPEG stream connections ──
_video_clients       : int   = 0

# ─────────────────────────────────────────────────────────────────────────────
# SHARED STATE
# ─────────────────────────────────────────────────────────────────────────────
state: dict = {
    "system_status":"starting","temperature":None,"humidity":None,
    "heater_status":"OFF","fan_status":"OFF","control_mode":"AUTO",
    "manual_last_action":0.0,"climate_updated":None,"sensor_ok":False,
    "nir_moisture":None,"nir_updated":None,"nir_ok":False,"nir_water_index":None,"nir_initial":None,
    "nir_drying_rate":None,"nir_remaining_min":None,"nir_completed":False,
    "nir_last_predict":0.0,"selected_food":DEFAULT_FOOD,"drying_active":False,
    "drying_started":None,"drying_start_mono":0.0,"model_loaded":False,
    "camera_online":False,"detected_classes":[],"unique_classes":[],
    "count":0,"ai_image":None,"ai_timestamp":None,"ai_status":"waiting",
    "yolo_no_product":False,"yolo_abnormal":False,"heater_on_secs":0.0,
    "fan_on_secs":0.0,"elapsed_secs":0.0,"_last_usage_tick":0.0,
}

chart_data = {
    "labels":deque(maxlen=CHART_BUFFER_SIZE), "temp":deque(maxlen=CHART_BUFFER_SIZE),
    "humidity":deque(maxlen=CHART_BUFFER_SIZE), "moisture":deque(maxlen=CHART_BUFFER_SIZE),
}

_model=None; _usb_cap=None; _latest_boxes=[]; _bg_threads=[]; _alerts=[]; _alert_dedup={}

# ─────────────────────────────────────────────────────────────────────────────
# ALERT SYSTEM  [PATCH-8: _alert_dedup pruned to prevent memory growth]
# ─────────────────────────────────────────────────────────────────────────────
def _fire_alert(level: str, key: str, message: str):
    now = time.time()
    with _alert_lock:
        if now - _alert_dedup.get(key, 0) < 3600: return
        _alert_dedup[key] = now
        # PATCH-8: prune old dedup entries
        if len(_alert_dedup) > 200:
            oldest = sorted(_alert_dedup, key=_alert_dedup.get)[:50]
            for k in oldest: del _alert_dedup[k]
        entry = {"ts":datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level":level, "message":message}
        _alerts.append(entry)
        if len(_alerts) > 100: _alerts.pop(0)
    try:
        with open(ALERT_FILE, "a") as f: f.write(f"{entry['ts']} [{level}] {message}\n")
    except Exception: pass
    log.warning(f"ALERT [{level}] {message}")

# ─────────────────────────────────────────────────────────────────────────────
# CSV LOGGER
# ─────────────────────────────────────────────────────────────────────────────
_CSV_HEADER = ["timestamp","food","temp","humidity","moisture","mode","status","heater","fan"]

def _init_csv():
    if not CSV_FILE.exists():
        try:
            with open(CSV_FILE,"w",newline="") as f: csv.writer(f).writerow(_CSV_HEADER)
        except Exception as e: log.warning(f"CSV init: {e}")

def _log_csv_row():
    with _lock:
        row = [datetime.now().strftime("%Y-%m-%d %H:%M:%S"), state["selected_food"],
               f"{state['temperature']:.1f}" if state['temperature'] is not None else "",
               f"{state['humidity']:.1f}" if state['humidity'] is not None else "",
               f"{state['nir_moisture']:.1f}" if state['nir_moisture'] is not None else "",
               state["control_mode"],
               "completed" if state["nir_completed"] else ("drying" if state["drying_active"] else "idle"),
               state["heater_status"], state["fan_status"]]
    with _csv_lock:
        try:
            with open(CSV_FILE,"a",newline="") as f: csv.writer(f).writerow(row)
        except Exception: pass

# ─────────────────────────────────────────────────────────────────────────────
# HARDWARE IMPORTS
# ─────────────────────────────────────────────────────────────────────────────
try:
    import RPi.GPIO as GPIO
    GPIO.setmode(GPIO.BCM); GPIO.setwarnings(False)
    GPIO.setup(HEATER_PIN,GPIO.OUT); GPIO.setup(FAN_PIN,GPIO.OUT)
    GPIO.output(HEATER_PIN,GPIO.LOW); GPIO.output(FAN_PIN,GPIO.LOW)
    _GPIO_AVAILABLE = True; log.info("GPIO initialised.")
except Exception as _e:
    _GPIO_AVAILABLE = False; GPIO = None
    log.warning(f"GPIO unavailable ({_e}). Relay control disabled.")

try:
    import board, adafruit_dht
    _dht_sensor = adafruit_dht.DHT11(getattr(board, f"D{SENSOR_PIN}"))
    _DHT_AVAILABLE = True; log.info(f"DHT11 on GPIO {SENSOR_PIN}.")
except Exception as _e:
    _dht_sensor = None; _DHT_AVAILABLE = False
    log.warning(f"DHT unavailable ({_e}). Simulating sensor.")

try:
    from ultralytics import YOLO as _YOLO_CLASS
    _YOLO_IMPORTABLE = True
except Exception:
    _YOLO_IMPORTABLE = False
    log.warning("ultralytics not installed. AI detection disabled.")

# ── FEAT-LCD-01 [v8.0.6]: import RPLCD for 16x2 I2C LCD ──
try:
    from RPLCD.i2c import CharLCD as _CharLCD
    _LCD_IMPORTABLE = True
except ImportError:
    _CharLCD = None
    _LCD_IMPORTABLE = False
    log.warning("RPLCD not installed. LCD display disabled. pip install RPLCD")

# ─────────────────────────────────────────────────────────────────────────────
# AS7263 NIR DRIVER
# ─────────────────────────────────────────────────────────────────────────────
class AS7263Driver:
    REG_STATUS=0x00; REG_WRITE=0x01; REG_READ=0x02; VREG_CONTROL=0x04
    VREG_LED=0x07; VREG_R_CAL=0x14; VREG_S_CAL=0x18; VREG_T_CAL=0x1C
    VREG_U_CAL=0x20; VREG_V_CAL=0x24; VREG_W_CAL=0x28
    TX_VALID=0x02; RX_VALID=0x01; DATA_RDY=0x02

    # ── FIX-NIR-LED [CRITICAL]: LED register bit layout (virtual reg 0x07):
    #      Bit 0     : LED_IND enable (indicator LED)
    #      Bits 2-1  : LED_IND current (00=1mA, 01=2mA, 10=4mA, 11=8mA)
    #      Bit 3     : LED_DRV enable (main illumination LED)
    #      Bits 5-4  : LED_DRV current (00=12.5mA, 01=25mA, 10=50mA, 11=100mA)
    #    Old value 0x08 = 12.5mA, set only at init — LED was off during reads.
    #    New value 0x38 = 100mA drive LED ON. Also re-enabled before every read. ──
    LED_DRV_ON = 0x38    # bit3=DRV_EN, bits5-4=11 (100mA)
    LED_DRV_OFF = 0x00

    def __init__(self, bus=1, addr=NIR_I2C_ADDR):
        import smbus2
        self._bus=smbus2.SMBus(bus); self._addr=addr
        self._write_virtual(self.VREG_CONTROL,0x3C)
        self._write_virtual(self.VREG_LED, self.LED_DRV_ON)
        time.sleep(0.5); log.info(f"AS7263 at I2C bus {bus}, addr 0x{addr:02X}. LED=100mA.")

    def _wait_tx(self):
        start=time.monotonic()
        while time.monotonic()-start<3.0:
            if not(self._bus.read_byte_data(self._addr,self.REG_STATUS)&self.TX_VALID): return
            time.sleep(0.005)
        raise TimeoutError("AS7263 TX timeout")

    def _wait_rx(self):
        start=time.monotonic()
        while time.monotonic()-start<3.0:
            if self._bus.read_byte_data(self._addr,self.REG_STATUS)&self.RX_VALID: return
            time.sleep(0.005)
        raise TimeoutError("AS7263 RX timeout")

    def _write_virtual(self,v,val):
        self._wait_tx(); self._bus.write_byte_data(self._addr,self.REG_WRITE,v|0x80)
        self._wait_tx(); self._bus.write_byte_data(self._addr,self.REG_WRITE,val)

    def _read_virtual(self,v):
        self._wait_tx(); self._bus.write_byte_data(self._addr,self.REG_WRITE,v)
        self._wait_rx(); return self._bus.read_byte_data(self._addr,self.REG_READ)

    def _read_float(self,v):
        return struct.unpack(">f",bytes(self._read_virtual(v+i) for i in range(4)))[0]

    def trigger_measurement(self): self._write_virtual(self.VREG_CONTROL,0x3C)

    def data_ready(self): return bool(self._read_virtual(self.VREG_CONTROL)&self.DATA_RDY)

    def read_channels(self):
        # ── FIX-NIR-LED [CRITICAL]: re-enable LED before every measurement.
        #    Some AS7263 modules reset LED state after each one-shot measurement.
        #    Without this, the sensor reads ambient light → constant values → 5%. ──
        self._write_virtual(self.VREG_LED, self.LED_DRV_ON)
        time.sleep(0.01)  # brief settle time for LED
        self.trigger_measurement()
        start=time.monotonic()
        # ── FIX NEW-BUG-04 [HIGH]: track whether loop exited via data_ready or timeout ──
        ready=False
        while time.monotonic()-start<3.0:
            if self.data_ready():
                ready=True   # ── FIX NEW-BUG-04 [HIGH]: mark ready only on actual data_ready ──
                break
            time.sleep(0.1)
        # ── FIX NEW-BUG-04 [HIGH]: reject stale data — never read channels after timeout ──
        if not ready:
            self._write_virtual(self.VREG_LED, self.LED_DRV_OFF)  # LED off on failure too
            raise TimeoutError("AS7263 data_ready timeout — stale data not returned")
        channels = {"R_610nm":self._read_float(self.VREG_R_CAL),"S_680nm":self._read_float(self.VREG_S_CAL),
                "T_730nm":self._read_float(self.VREG_T_CAL),"U_760nm":self._read_float(self.VREG_U_CAL),
                "V_810nm":self._read_float(self.VREG_V_CAL),"W_860nm":self._read_float(self.VREG_W_CAL)}
        # Turn LED off between reads to reduce heat and extend LED lifetime
        self._write_virtual(self.VREG_LED, self.LED_DRV_OFF)
        return channels

    def moisture_percent(self, baseline: dict = None):
        """Compute moisture % using U_760nm water absorption (Beer-Lambert style).

        Science:
          Water has a strong absorption peak near 760nm. Your calibration data showed:
            - Air:     U_760 = 578.78
            - Wet food: U_760 = 218.51  →  62% absorbed by water
            - R_610nm:  stayed ~same    →  no water absorption (reference)

          Formula (industry-standard NIR moisture measurement):
            1. normalize out intensity drift:  r_760 = U_760 / R_610  (per-read)
            2. compare to air baseline ratio:   baseline_r = U_760_air / R_610_air
            3. absorbance (Beer-Lambert):       A = -log10(r_760 / baseline_r)
            4. scale to %:                      moisture = A / A_sat * 100

          Why this is more accurate than averaging U + V:
            - V_810nm is NOT a water band in this wavelength range; averaging it in
              adds noise. U_760 is THE dominant NIR water feature here.
            - Beer-Lambert (log scale) is linear in concentration, unlike ratios.
            - R_610 normalization cancels LED intensity drift & surface reflection.
        """
        import math
        ch = self.read_channels()
        total = sum(ch.values())
        if total < 1.0:
            return 0.0, 0.0, ch

        # Guard against dead channels
        R = max(0.01, ch["R_610nm"])
        U = max(0.01, ch["U_760nm"])

        # ── FALLBACK (no baseline yet) ──
        if baseline is None or "R_610nm" not in baseline or "U_760nm" not in baseline:
            r_ratio = U / R
            # Rough default: in air r_ratio ≈ 0.10 (wet ≈ 0.03). Adjust NIR_AIR_RATIO after calibration.
            air_ratio_default = float(os.environ.get("NIR_AIR_RATIO", "0.10"))
            absorbance = max(0.0, -math.log10(max(0.001, r_ratio / air_ratio_default)))
            a_sat = float(os.environ.get("NIR_A_SAT", "0.80"))
            pct = (absorbance / max(0.01, a_sat)) * 100.0
            log.debug(f"NIR fallback: r_ratio={r_ratio:.4f} A={absorbance:.4f} pct={pct:.1f}%")
            return round(max(0.0, min(100.0, pct)), 1), round(absorbance, 4), ch

        # ── BEER-LAMBERT METHOD (baseline available) ──
        # Step 1: normalize U by R to remove intensity drift (per-read correction)
        r_ratio = U / R

        # Step 2: baseline ratio from air (what "dry / no sample" looks like)
        R_base = max(0.01, baseline["R_610nm"])
        U_base = max(0.01, baseline["U_760nm"])
        baseline_ratio = U_base / R_base

        # Step 3: absorbance A = -log10(T) where T = sample_ratio / air_ratio
        #         A = 0   → no water (sample ratio == air ratio)
        #         A = 1   → 90% light absorbed by water
        #         A = 2   → 99% absorbed
        transmittance = r_ratio / baseline_ratio
        absorbance = -math.log10(max(0.001, transmittance))
        absorbance = max(0.0, absorbance)   # clamp (dry-than-air gives negative)

        # Step 4: scale to 0-100%
        #   From your data: wet sample U/R = 218.51/7056.83 = 0.0310
        #                   air U/R = 578.78/5863.75 = 0.0987
        #                   transmittance = 0.314, absorbance = 0.503
        #   NIR_A_SAT=0.80 → 63% for your wet sample; tune to match reality.
        a_sat = float(os.environ.get("NIR_A_SAT", "0.80"))
        pct = (absorbance / max(0.01, a_sat)) * 100.0

        # Diagnostic logging
        self.__class__._diag_count = getattr(self.__class__, '_diag_count', 0) + 1
        count = self.__class__._diag_count
        if count <= 10 or count % 30 == 0:
            log.info(f"NIR READ #{count} | R610={ch['R_610nm']:.1f} U760={ch['U_760nm']:.1f} | "
                     f"r_ratio={r_ratio:.4f} base={baseline_ratio:.4f} T={transmittance:.4f} | "
                     f"A={absorbance:.4f} / A_sat={a_sat} → pct={pct:.1f}%")

        return round(max(0.0, min(100.0, pct)), 1), round(absorbance, 4), ch

    def calibrate_baseline(self, n_samples: int = 5) -> dict:
        """Take n_samples readings of open air and average them for baseline."""
        log.info(f"NIR BASELINE: taking {n_samples} air readings...")
        samples = []
        for i in range(n_samples):
            ch = self.read_channels()
            samples.append(ch)
            log.info(f"  Baseline sample {i+1}/{n_samples}: total={sum(ch.values()):.1f}")
            if i < n_samples - 1:
                time.sleep(1.0)
        baseline = {}
        for key in samples[0]:
            baseline[key] = round(sum(s[key] for s in samples) / len(samples), 4)
        baseline["_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        baseline["_total"] = round(sum(baseline[k] for k in samples[0]), 2)
        # Precompute and log the critical air_ratio (U_760 / R_610)
        air_ratio = baseline["U_760nm"] / max(0.01, baseline["R_610nm"])
        baseline["_air_ratio_U_R"] = round(air_ratio, 6)
        log.info(f"NIR BASELINE complete: total={baseline['_total']}, "
                 f"air_ratio(U/R)={air_ratio:.4f}, channels={baseline}")
        return baseline

try:
    _nir_sensor=AS7263Driver(); _NIR_AVAILABLE=True
except Exception as _e:
    _nir_sensor=None; _NIR_AVAILABLE=False
    log.warning(f"AS7263 unavailable ({_e}). Simulating NIR.")

# ─────────────────────────────────────────────────────────────────────────────
# NIR BASELINE (air reference for reflectance-based moisture)
# ─────────────────────────────────────────────────────────────────────────────
NIR_BASELINE_FILE = BASE_DIR / "nir_baseline.json"
_nir_baseline: dict = None  # loaded at startup or via /nir_calibrate

def _load_nir_baseline():
    """Load saved air baseline from disk. Returns dict or None."""
    global _nir_baseline
    if NIR_BASELINE_FILE.exists():
        try:
            with open(NIR_BASELINE_FILE) as f:
                _nir_baseline = json.load(f)
            log.info(f"NIR baseline loaded: total={_nir_baseline.get('_total','?')} "
                     f"from {_nir_baseline.get('_timestamp','unknown')}")
            return _nir_baseline
        except Exception as e:
            log.warning(f"NIR baseline load failed: {e}")
    else:
        log.warning("No NIR baseline file found. Hit /nir_calibrate (point sensor at open air) "
                     "to create one. Using fallback ratio method until then.")
    return None

def _save_nir_baseline(baseline: dict):
    """Save air baseline to disk."""
    global _nir_baseline
    _nir_baseline = baseline
    try:
        with open(NIR_BASELINE_FILE, "w") as f:
            json.dump(baseline, f, indent=2)
        log.info(f"NIR baseline saved to {NIR_BASELINE_FILE}")
    except Exception as e:
        log.error(f"NIR baseline save failed: {e}")

# Auto-load on startup
_load_nir_baseline()

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def _update_system_status():
    m,c,s=state["model_loaded"],state["camera_online"],state["sensor_ok"]
    state["system_status"]="running" if(m and c and s) else("error" if not m and not c and not s else "degraded")

def _gpio_write(pin:int,value:bool):
    if _GPIO_AVAILABLE and not _stop_event.is_set():
        try: GPIO.output(pin,GPIO.HIGH if value else GPIO.LOW)
        except Exception as e:
            if not _stop_event.is_set(): log.error(f"GPIO pin {pin}: {e}")

def _relays_off_immediate(): _gpio_write(HEATER_PIN,False); _gpio_write(FAN_PIN,False)

def _load_model()->bool:
    global _model,_last_model_reload
    if not _YOLO_IMPORTABLE: return False
    # ── FIX BUG-04 [CRITICAL]: _model_load_lock serialises all loader threads ──
    with _model_load_lock:
        with _lock:
            if _last_model_reload>0 and (time.monotonic()-_last_model_reload)<MODEL_RELOAD_BACKOFF:
                return False
            # Reserve slot IMMEDIATELY inside lock to prevent duplicate concurrent loads
            _last_model_reload=time.monotonic()  # ── FIX BUG-04: atomic reservation ──
        try:
            if not MODEL_PATH.exists(): raise FileNotFoundError(f"Model not found: {MODEL_PATH}")
            new_model=_YOLO_CLASS(str(MODEL_PATH))  # slow — done OUTSIDE _lock
            with _lock:
                _model=new_model; state["model_loaded"]=True
                _update_system_status()
            log.info("YOLO model loaded.")
            return True
        except Exception as e:
            log.error(f"Model load failed: {e}")
            with _lock:
                state["model_loaded"]=False; state["ai_status"]="model_error"
                _update_system_status()
            return False

def _try_usb_camera()->bool:
    global _usb_cap
    for idx in range(3):
        try:
            cap=cv2.VideoCapture(idx)
            if not cap.isOpened(): cap.release(); continue
            cap.set(cv2.CAP_PROP_FRAME_WIDTH,640); cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
            cap.set(cv2.CAP_PROP_FPS,15); cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
            with _cam_lock:
                # ── FIX NEW-BUG-05 [MEDIUM]: release existing V4L2 handle before overwriting
                #    to prevent file-descriptor exhaustion after repeated reconnect cycles ──
                if _usb_cap is not None:
                    try: _usb_cap.release()
                    except: pass
                _usb_cap=cap
            log.info(f"Camera on index {idx}."); return True
        except Exception as e: log.warning(f"Camera {idx}: {e}")
    return False

def _init_camera()->bool:
    for attempt in range(1,CAMERA_RETRY_COUNT+1):
        log.info(f"Camera init attempt {attempt}/{CAMERA_RETRY_COUNT}...")
        if _try_usb_camera():
            with _lock: state["camera_online"]=True; _update_system_status()
            return True
        if attempt<CAMERA_RETRY_COUNT: sleep(CAMERA_RETRY_DELAY)
    log.error("All camera attempts failed.")
    with _lock: state["camera_online"]=False; state["ai_status"]="camera_error"; _update_system_status()
    _fire_alert("ERROR","camera_fail","Camera could not be initialised.")
    return False

def _capture_frame():
    try:
        with _cam_lock:
            if _usb_cap is None or not _usb_cap.isOpened(): return None
            for _ in range(2): _usb_cap.grab()
            ret,frame=_usb_cap.retrieve()
        return frame if ret and frame is not None else None
    except Exception as e: log.error(f"Frame capture: {e}"); return None

def _release_camera():
    global _usb_cap
    with _cam_lock:
        if _usb_cap is not None:
            try: _usb_cap.release(); log.info("Camera released.")
            except Exception as e: log.warning(f"Camera release: {e}")
            finally: _usb_cap=None

def _make_placeholder_frame(w,h,text):
    frame=np.zeros((h,w,3),dtype="uint8")
    (tw,th),_=cv2.getTextSize(text,cv2.FONT_HERSHEY_SIMPLEX,1.0,2)
    cv2.putText(frame,text,((w-tw)//2,(h+th)//2),cv2.FONT_HERSHEY_SIMPLEX,1.0,(80,80,80),2)
    return frame

# ─────────────────────────────────────────────────────────────────────────────
# MJPEG STREAM
# ─────────────────────────────────────────────────────────────────────────────
def _generate_stream():
    _backoff=1.0
    while not _stop_event.is_set():
        frame=_capture_frame()
        if frame is None:
            _release_camera(); time.sleep(_backoff)
            if _try_usb_camera():
                with _lock: state["camera_online"]=True; _update_system_status()
                _backoff=1.0
            else:
                with _lock: state["camera_online"]=False; _update_system_status()
                _backoff=min(_backoff*2,30.0)
            pf=_make_placeholder_frame(640,480,"Camera Offline - Reconnecting")
            ret,buf=cv2.imencode(".jpg",pf,[cv2.IMWRITE_JPEG_QUALITY,60])
            if ret: yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"+buf.tobytes()+b"\r\n"
            time.sleep(0.5); continue
        _backoff=1.0; frame=cv2.resize(frame,(640,480))
        with _boxes_lock: boxes=list(_latest_boxes)
        for(x1,y1,x2,y2,label,color) in boxes:
            x1,y1=max(0,x1),max(0,y1); x2,y2=min(639,x2),min(479,y2)
            cv2.rectangle(frame,(x1,y1),(x2,y2),color,2)
            (tw,th),_=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,0.55,1)
            cv2.rectangle(frame,(x1,y1-th-8),(x1+tw+6,y1),color,-1)
            cv2.putText(frame,label,(x1+3,y1-4),cv2.FONT_HERSHEY_SIMPLEX,0.55,(255,255,255),1)
        with _lock:
            t=f"{state['temperature']:.0f}C" if state['temperature'] is not None else "--C"
            h=f"{state['humidity']:.0f}%" if state['humidity'] is not None else "--%"
            m=f"M:{state['nir_moisture']:.0f}%" if state['nir_moisture'] is not None else "M:--"
        cv2.putText(frame,f"{datetime.now().strftime('%H:%M:%S')} | T:{t} H:{h} {m}",
                    (8,468),cv2.FONT_HERSHEY_SIMPLEX,0.48,(0,255,100),1,cv2.LINE_AA)
        ret,buf=cv2.imencode(".jpg",frame,[cv2.IMWRITE_JPEG_QUALITY,75])
        if ret: yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"+buf.tobytes()+b"\r\n"
        time.sleep(0.03)

# ─────────────────────────────────────────────────────────────────────────────
# YOLO INFERENCE
# ─────────────────────────────────────────────────────────────────────────────
def _run_inference_on_frame(frame)->list:
    global _latest_boxes
    with _lock: model_ref=_model
    if model_ref is None or frame is None: return []
    infer=cv2.resize(frame,(INFER_SIZE,INFER_SIZE))
    results=model_ref(infer,imgsz=INFER_SIZE,conf=CONF_THRESHOLD,half=False,verbose=False)
    # ── FIX BUG-17 [LOW]: merged two loops into one to eliminate redundant tensor access ──
    detected=[]; new_boxes=[]; sx=640.0/INFER_SIZE; sy=480.0/INFER_SIZE
    annotated=infer.copy()
    for r in results:
        for box in r.boxes:
            x1,y1,x2,y2=map(int,box.xyxy[0])
            cls_id=int(box.cls[0]); cls_name=model_ref.names.get(cls_id,str(cls_id))
            conf=float(box.conf[0]); color=COLORS[cls_id%len(COLORS)]
            detected.append(cls_name)
            new_boxes.append((int(x1*sx),int(y1*sy),int(x2*sx),int(y2*sy),
                              f"{cls_name} {conf:.2f}",color))
            # Annotation drawn in same pass (BUG-17 fix)
            cv2.rectangle(annotated,(x1,y1),(x2,y2),color,2)
            (tw,th),_=cv2.getTextSize(cls_name,cv2.FONT_HERSHEY_SIMPLEX,0.7,2)
            cv2.rectangle(annotated,(x1,y1-th-10),(x1+tw+6,y1),color,-1)
            cv2.putText(annotated,cls_name,(x1+3,y1-5),cv2.FONT_HERSHEY_SIMPLEX,0.7,(255,255,255),2)
    with _boxes_lock: _latest_boxes=new_boxes
    try:
        uid=uuid.uuid4().hex[:8]; out_path=str(RESULT_FOLDER/f"result_{uid}.jpg")
        cv2.imwrite(out_path,annotated)
        all_r=sorted(glob.glob(str(RESULT_FOLDER/"*.jpg")),key=os.path.getmtime)
        for fp in all_r[:max(0,len(all_r)-MAX_RESULT_IMAGES)]:
            try: os.remove(fp)
            except: pass
        with _lock: state["ai_image"]=f"result_{uid}.jpg"; state["ai_timestamp"]=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e: log.error(f"Save annotated: {e}")
    try: del results
    except NameError: pass
    gc.collect()
    return detected

# ─────────────────────────────────────────────────────────────────────────────
# NIR PREDICTION  [PATCH-2: GPIO moved OUTSIDE _lock]
# ─────────────────────────────────────────────────────────────────────────────
def _update_nir_prediction():
    now=time.monotonic()
    with _lock:
        active=state["drying_active"]; current_m=state["nir_moisture"]
        food=state["selected_food"]; initial_m=state["nir_initial"]
        start_mono=state["drying_start_mono"]; last_predict=state["nir_last_predict"]
        completed=state["nir_completed"]
    if not active or current_m is None: return
    target_m=FOOD_PROFILES[food]["target_moisture"]
    with _lock:
        if state["nir_initial"] is None and state["drying_active"]:
            state["nir_initial"]=current_m
            log.info(f"NIR: initial moisture = {current_m}%"); return
    if completed: return

    # PATCH-2: Use a flag, call GPIO OUTSIDE lock
    should_stop_relays=False
    if current_m<=target_m:
        with _lock:
            if not state["nir_completed"]:
                state["nir_completed"]=True
                state["drying_active"]=False
                state["heater_status"]="OFF"
                state["fan_status"]="OFF"
                should_stop_relays=True
        if should_stop_relays:
            _relays_off_immediate()  # GPIO called OUTSIDE _lock
            _fire_alert("INFO","drying_complete",
                        f"Drying COMPLETED for {food}. Moisture {current_m}% <= target {target_m}%.")
            log.info(f"Drying COMPLETED food={food} moisture={current_m}% target={target_m}%")
        return

    if now-last_predict<NIR_PREDICT_INTERVAL: return
    if start_mono<=0 or initial_m is None: return
    elapsed_hours=(now-start_mono)/3600.0
    if elapsed_hours<0.5: return
    moisture_lost=initial_m-current_m
    if moisture_lost<=0:
        with _lock: state["nir_last_predict"]=now; return
    drying_rate=moisture_lost/elapsed_hours
    remaining_mins=round((current_m-target_m)/drying_rate*60) if drying_rate>0.001 else None
    with _lock:
        state["nir_drying_rate"]=round(drying_rate,2)
        state["nir_remaining_min"]=remaining_mins
        state["nir_last_predict"]=now
    log.info(f"NIR Prediction: rate={drying_rate:.2f}%/h remaining~{remaining_mins}min")

# ─────────────────────────────────────────────────────────────────────────────
# NIR SIMULATION
# ─────────────────────────────────────────────────────────────────────────────
_sim_moisture:float=75.0; _sim_last_tick:float=0.0

def _simulate_nir_moisture()->float:
    global _sim_moisture,_sim_last_tick
    now=time.monotonic()
    with _lock: active=state["drying_active"]; temp=state["temperature"] or 25.0
    with _sim_lock:
        elapsed=max(0,now-_sim_last_tick if _sim_last_tick>0 else 0)
        _sim_last_tick=now
        if active and elapsed>0:
            _sim_moisture=max(0.0,_sim_moisture-(max(0.001,(temp-20.0)/40.0)*0.05)*elapsed)
        elif not active: _sim_moisture=min(75.0,_sim_moisture+0.002*elapsed)
        return round(_sim_moisture,1)

# ─────────────────────────────────────────────────────────────────────────────
# CLIMATE LOOP  [PATCH-1: overheat check OUTSIDE cooldown block]
# ─────────────────────────────────────────────────────────────────────────────
def climate_loop():
    global _dht_fail_streak,_last_valid_temp,_last_valid_humidity,_last_valid_time,_last_relay_toggle
    log.info("ClimateLoop started.")
    while not _stop_event.is_set():
        try:
            temperature,humidity=None,None
            if _DHT_AVAILABLE and _dht_sensor is not None:
                try:
                    temperature=_dht_sensor.temperature; humidity=_dht_sensor.humidity
                    if temperature is not None and humidity is not None:
                        _last_valid_temp=temperature; _last_valid_humidity=humidity
                        _last_valid_time=time.monotonic()
                except Exception as e: log.debug(f"DHT read: {e}")
            if temperature is None and _DHT_AVAILABLE and _last_valid_temp is not None:
                if (time.monotonic()-_last_valid_time)<SENSOR_TIMEOUT_SECS:
                    temperature=_last_valid_temp; humidity=_last_valid_humidity
            if temperature is None and not _DHT_AVAILABLE:
                import math
                # ── FIX BUG-13 [MEDIUM]: time.monotonic() avoids NTP clock-jump spikes ──
                temperature=52.0+math.sin(time.monotonic()/60)*3
                humidity=38.0+math.cos(time.monotonic()/45)*5

            manual_revert=False
            # ── FIX BUG-06 [HIGH]: collect alerts here; fire AFTER releasing _lock ──
            _pending_alerts=[]
            with _lock:
                now_mono=time.monotonic()
                if temperature is not None and humidity is not None:
                    state["temperature"]=round(temperature,1); state["humidity"]=round(humidity,1)
                    state["climate_updated"]=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    state["sensor_ok"]=True; _dht_fail_streak=0; _update_system_status()
                elif _DHT_AVAILABLE:
                    _dht_fail_streak+=1
                    # BUG-06: append to list instead of calling _fire_alert directly inside lock
                    if _dht_fail_streak==DHT_FAIL_THRESHOLD: _pending_alerts.append(("HIGH","dht_fail","DHT unstable"))
                    if _dht_fail_streak>=DHT_FAIL_THRESHOLD and state["sensor_ok"]:
                        state["sensor_ok"]=False; _update_system_status()

                if state["temperature"] is not None:
                    profile0=FOOD_PROFILES.get(state["selected_food"],FOOD_PROFILES[DEFAULT_FOOD])
                    # ── FEAT-05 [v8.0.5]: warn when temp reaches fan_on threshold ──
                    if state["temperature"]>=profile0["fan_on"]:
                        _pending_alerts.append(("WARNING","high_temp",
                                    f"Temperature {state['temperature']}C >= fan_on threshold {profile0['fan_on']}C!"))

                food=state["selected_food"]; profile=FOOD_PROFILES.get(food,FOOD_PROFILES[DEFAULT_FOOD])
                mode=state["control_mode"]; temp_ok=state["temperature"]; hum_ok=state["humidity"]
                prev_heater=state["heater_status"]; prev_fan=state["fan_status"]

                if not state["drying_active"] and state["control_mode"]!="MANUAL":
                    state["heater_status"]="OFF"; state["fan_status"]="OFF"
                elif mode=="MANUAL":
                    # ── FIX MANUAL-02 [HIGH]: MANUAL check moved BEFORE system_status=="error"
                    #    so that error state does not silently override manual relay commands
                    #    every 3 seconds. Manual mode is an intentional operator override. ──
                    if state["manual_last_action"]>0 and (now_mono-state["manual_last_action"])>1800:
                        state["control_mode"]="AUTO"; state["heater_status"]="OFF"; state["fan_status"]="OFF"
                        manual_revert=True
                elif state["system_status"]=="error":
                    state["heater_status"]="OFF"; state["fan_status"]="OFF"
                elif mode=="AUTO":
                    if not state["sensor_ok"] or temp_ok is None:
                        if state["heater_status"]=="ON" or state["fan_status"]=="ON":
                            state["heater_status"]="OFF"; state["fan_status"]="OFF"
                            _pending_alerts.append(("CRITICAL","sensor_blindness",
                                        "Sensor failure - relays forced OFF for safety."))
                    else:
                        # ── FEAT-01 [v8.0.5]: dual-band temperature control ──
                        heater_on_t  = profile["heater_on"]
                        heater_off_t = profile["heater_off"]
                        fan_on_t     = profile["fan_on"]
                        fan_off_t    = profile["fan_off"]
                        overheat_t   = fan_on_t + 10   # ── FEAT-03: overheat = fan_on+10 ──

                        # OVERHEAT SAFETY — always runs, no cooldown gate, highest priority
                        if temp_ok >= overheat_t:
                            if state["heater_status"]=="ON":
                                state["heater_status"]="OFF"; _last_relay_toggle=now_mono
                                log.warning(f"HEATER SAFETY: {temp_ok}C >= {overheat_t}C - OFF.")
                            # ensure fan is ON to cool down the chamber
                            if state["fan_status"]=="OFF":
                                state["fan_status"]="ON"; _last_relay_toggle=now_mono
                            _pending_alerts.append(("CRITICAL","heater_overheat",
                                        f"Overheat: {temp_ok}C >= {overheat_t}C. "
                                        f"Heater forced OFF, Fan forced ON."))

                        # NORMAL DUAL-BAND CONTROL — subject to cooldown
                        elif now_mono-_last_relay_toggle>=RELAY_COOLDOWN_SECS:

                            # ── BOTTOM BAND: heater controls low-temperature zone ──
                            if temp_ok < heater_on_t and state["heater_status"]=="OFF":
                                state["heater_status"]="ON"; _last_relay_toggle=now_mono
                                log.info(f"HEATER ON: {temp_ok}C < {heater_on_t}C")
                            elif temp_ok >= heater_off_t and state["heater_status"]=="ON":
                                state["heater_status"]="OFF"; _last_relay_toggle=now_mono
                                log.info(f"HEATER OFF: {temp_ok}C >= {heater_off_t}C")

                            # ── TOP BAND: fan controls high-temperature zone ──
                            if temp_ok >= fan_on_t and state["fan_status"]=="OFF":
                                state["fan_status"]="ON"; _last_relay_toggle=now_mono
                                log.info(f"FAN ON: {temp_ok}C >= {fan_on_t}C")
                            elif temp_ok <= fan_off_t and state["fan_status"]=="ON":
                                state["fan_status"]="OFF"; _last_relay_toggle=now_mono
                                log.info(f"FAN OFF: {temp_ok}C <= {fan_off_t}C")

                        # ── Safety net: heater and fan must never run simultaneously ──
                        # (should never trigger given correct threshold spacing)
                        if state["heater_status"]=="ON" and state["fan_status"]=="ON":
                            state["heater_status"]="OFF"
                            log.warning("Mutual exclusion: heater forced OFF (both ON detected)")

                # ── FIX BUG-02 [CRITICAL]: capture desired GPIO states inside lock, write outside ──
                heater_on=(state["heater_status"]=="ON")
                fan_on=(state["fan_status"]=="ON")
                tick=now_mono
                if state["_last_usage_tick"]>0:
                    dt=tick-state["_last_usage_tick"]
                    if prev_heater=="ON": state["heater_on_secs"]+=dt
                    if prev_fan=="ON": state["fan_on_secs"]+=dt
                    if state["drying_active"]: state["elapsed_secs"]+=dt
                state["_last_usage_tick"]=tick
                climate_snap=(state["temperature"],state["humidity"],state["nir_moisture"])

            # ── FIX BUG-02 [CRITICAL]: GPIO writes OUTSIDE _lock ──
            _gpio_write(HEATER_PIN,heater_on)
            _gpio_write(FAN_PIN,fan_on)

            # PATCH-2 (original): GPIO for manual revert called OUTSIDE lock
            if manual_revert:
                _gpio_write(HEATER_PIN,False); _gpio_write(FAN_PIN,False)
                _pending_alerts.append(("WARNING","manual_timeout","Manual mode auto-reverted after 30min."))

            # ── FIX BUG-06 [HIGH]: fire all collected alerts OUTSIDE _lock (no I/O under lock) ──
            for lvl,key,msg in _pending_alerts:
                _fire_alert(lvl,key,msg)

            with _chart_lock:
                chart_data["labels"].append(datetime.now().strftime("%H:%M:%S"))
                chart_data["temp"].append(round(climate_snap[0],1) if climate_snap[0] else None)
                chart_data["humidity"].append(round(climate_snap[1],1) if climate_snap[1] else None)
                chart_data["moisture"].append(round(climate_snap[2],1) if climate_snap[2] else None)
        except Exception as e: log.error(f"ClimateLoop error: {e}")
        _stop_event.wait(CLIMATE_INTERVAL)
    log.info("ClimateLoop stopped.")

# ─────────────────────────────────────────────────────────────────────────────
# NIR LOOP  [PATCH-7: EMA filter only on hardware, not simulation]
# ─────────────────────────────────────────────────────────────────────────────
def nir_loop():
    global _prev_nir_moisture,_nir_read_count
    log.info("NIRLoop started.")
    while not _stop_event.is_set():
        try:
            moisture=None; raw_wi=None
            if _NIR_AVAILABLE and _nir_sensor is not None:
                try:
                    raw_m, raw_wi, raw_ch=_nir_sensor.moisture_percent(_nir_baseline)
                    with _nir_lock:
                        # ── FIX NEW-BUG-07 [MEDIUM]: _nir_read_count increment moved INSIDE
                        #    _nir_lock so the increment and the <= 3 check are atomic ──
                        _nir_read_count+=1
                        # ── FIX BUG-08 [HIGH]: raw_m assigned unconditionally; EMA only deferred ──
                        if _nir_read_count <= 3:
                            moisture=raw_m              # warmup: use raw directly
                            _prev_nir_moisture=raw_m    # seed history
                        else:
                            # PATCH-7: EMA only on hardware reads
                            if _prev_nir_moisture is not None:
                                # ── FIX BUG-05 [HIGH]: 0.7*history + 0.3*raw (was inverted) ──
                                moisture=round(0.7*_prev_nir_moisture+0.3*raw_m,1)
                            else: moisture=raw_m
                            _prev_nir_moisture=moisture
                except Exception as e:
                    log.error(f"NIR read: {e}")
                    with _lock: state["nir_ok"]=False
            else:
                # ── FIX-NIR-SIM-01 [HIGH]: emit None instead of simulated data so charts
                #    show honest gaps rather than a fake decreasing moisture curve ──
                moisture = None
                # ── FIX-NIR-SIM-02 [HIGH]: alert once per hour so operators know the
                #    sensor is absent; dedup key prevents log spam every 10 seconds ──
                _fire_alert("WARNING", "nir_simulating",
                            "NIR sensor NOT connected — moisture values unavailable. "
                            "Do not rely on drying completion data.")

            if moisture is not None:
                # ── FIX-NIR-CAL-02 [HIGH]: floor changed from 5.0→0.0; the old 5%
                #    floor masked all low readings and, combined with the narrow
                #    calibration range, caused every sample to display exactly 5%. ──
                moisture=round(max(0.0,min(95.0,moisture)),1)
                with _lock:
                    state["nir_moisture"]=moisture
                    state["nir_water_index"]=raw_wi   # ── FIX-NIR-DIAG: expose raw sensor ratio ──
                    state["nir_updated"]=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    state["nir_ok"]=True
            _update_nir_prediction()
        except Exception as e: log.error(f"NIRLoop error: {e}")
        _stop_event.wait(NIR_READ_INTERVAL)
    log.info("NIRLoop stopped.")

# ─────────────────────────────────────────────────────────────────────────────
# DETECTION LOOP
# ─────────────────────────────────────────────────────────────────────────────
def detection_loop():
    global _ai_fail_count
    log.info("DetectionLoop started.")
    while not _stop_event.is_set():
        cycle_start=time.time()
        try:
            with _lock: cam_ok=state["camera_online"]; model_ok=state["model_loaded"]
            if not cam_ok:
                if _init_camera():
                    with _lock: state["camera_online"]=True; _update_system_status()
                    _fire_alert("INFO","camera_recover","Camera back online.")
                _sleep_detect(cycle_start); continue
            if not model_ok:
                _load_model()
                with _lock:
                    if not state["model_loaded"]: _sleep_detect(cycle_start); continue
            frame=_capture_frame()
            if frame is None:
                with _lock: state["camera_online"]=False; state["ai_status"]="camera_error"; _update_system_status()
                _sleep_detect(cycle_start); continue
            try:
                detected=_run_inference_on_frame(frame); unique=list(dict.fromkeys(detected))
                with _lock:
                    state["detected_classes"]=detected; state["unique_classes"]=unique
                    state["count"]=len(detected); state["ai_status"]="ok"; _ai_fail_count=0
                    is_drying=state["drying_active"]
                    state["yolo_no_product"]=(is_drying and len(detected)==0)
                    known=set(FOOD_PROFILES.keys())
                    state["yolo_abnormal"]=(is_drying and any(c.lower() not in known for c in unique))
            except Exception as e:
                log.error(f"Inference: {e}")
                do_reload=False
                with _lock:
                    _ai_fail_count+=1
                    if _ai_fail_count>=AI_FAIL_THRESHOLD: state["ai_status"]="error"; do_reload=True
                    else: state["ai_status"]="inference_error"
                if do_reload: _load_model(); _ai_fail_count=0
        except Exception as e: log.error(f"DetectionLoop: {e}")
        time.sleep(0.2); _sleep_detect(cycle_start)
    log.info("DetectionLoop stopped.")

def _sleep_detect(cycle_start:float):
    elapsed=time.time()-cycle_start
    sleep_for=max(DETECTION_MIN_GAP,DETECTION_INTERVAL-elapsed)
    _detect_now_event.wait(sleep_for); _detect_now_event.clear()

def csv_logging_loop():
    log.info("CSVLoggingLoop started.")
    while not _stop_event.is_set():
        try: _log_csv_row()
        except Exception as e: log.error(f"CSV: {e}")
        _stop_event.wait(CSV_LOG_INTERVAL)
    log.info("CSVLoggingLoop stopped.")

def memory_monitor_loop():
    try: import psutil
    except ImportError: log.warning("psutil not installed."); return
    log.info("MemoryMonitor started.")
    while not _stop_event.is_set():
        try:
            proc=psutil.Process(os.getpid())
            log.info(f"[MemMonitor] RSS={proc.memory_info().rss/1048576:.1f}MB CPU={proc.cpu_percent(interval=1):.1f}%")
        except Exception as e: log.error(f"MemMonitor: {e}")
        _stop_event.wait(300)
    log.info("MemoryMonitor stopped.")

# ─────────────────────────────────────────────────────────────────────────────
# 16×2 LCD LOOP  [FEAT-LCD v8.0.6]
# Rotates 3 screens every LCD_ROTATE_SECS seconds:
#   Screen 0: T:52C  H:38%     Screen 1: Moist:45.2%      Screen 2: ETA: 45 min
#             GRAPES|DRYING              HTR:ON  FAN:OFF              AUTO|67% done
# ─────────────────────────────────────────────────────────────────────────────
def _lcd_write(lcd, line1: str, line2: str):
    """Write two padded lines to the 16x2 LCD safely."""
    try:
        lcd.cursor_pos = (0, 0)
        lcd.write_string(line1.ljust(LCD_COLS)[:LCD_COLS])
        lcd.cursor_pos = (1, 0)
        lcd.write_string(line2.ljust(LCD_COLS)[:LCD_COLS])
    except Exception as e:
        log.debug(f"LCD write error: {e}")

def lcd_loop():
    # ── FEAT-LCD-01 [v8.0.6]: initialise 16x2 LCD; fail gracefully if absent ──
    if not _LCD_IMPORTABLE:
        log.info("LCDLoop: RPLCD not available, loop not started.")
        return
    lcd = None
    try:
        lcd = _CharLCD(
            i2c_expander="PCF8574",
            address=LCD_I2C_ADDR,
            port=LCD_I2C_BUS,
            cols=LCD_COLS,
            rows=LCD_ROWS,
            dotsize=8,
            auto_linebreaks=False,
        )
        lcd.backlight_enabled = True
        lcd.clear()
        _lcd_write(lcd, " RCEE  SOLAR    ", " DRYER  v8.0.6  ")
        log.info(f"LCD initialised at I2C bus {LCD_I2C_BUS} addr 0x{LCD_I2C_ADDR:02X}.")
        _stop_event.wait(2.0)   # show splash for 2 seconds
    except Exception as e:
        log.warning(f"LCD init failed ({e}). Display disabled.")
        return

    screen = 0
    log.info("LCDLoop started.")
    while not _stop_event.is_set():
        try:
            # ── take a consistent snapshot under _lock ──
            with _lock:
                temp      = state["temperature"]
                humidity  = state["humidity"]
                moisture  = state["nir_moisture"]
                food      = state["selected_food"]
                active    = state["drying_active"]
                heater    = state["heater_status"]
                fan       = state["fan_status"]
                mode      = state["control_mode"]
                eta       = state["nir_remaining_min"]
                completed = state["nir_completed"]
                nir_ok    = state["nir_ok"]
                # compute progress %
                nir_i = state["nir_initial"]
                prog  = 0
                if completed:
                    prog = 100
                elif nir_i and moisture:
                    p    = FOOD_PROFILES.get(food, {})
                    tgt  = p.get("target_moisture", 0)
                    rng  = nir_i - tgt
                    prog = int(min(100, max(0, ((nir_i - moisture) / rng) * 100))) if rng > 0 else 0

            # ── format helper ──
            def fmt_t(v): return f"{v:.0f}C" if v is not None else "--C"
            def fmt_h(v): return f"{v:.0f}%" if v is not None else "--%"
            def fmt_m(v): return f"{v:.1f}%" if v is not None else "--.-% "

            status_str = "COMPLETE" if completed else ("DRYING" if active else "IDLE   ")

            # ── FEAT-LCD-02 [v8.0.6]: 3 rotating screens ──
            if screen == 0:
                # Line1: T:52C  H:38%
                # Line2: GRAPES|DRYING
                t_str = f"T:{fmt_t(temp)}"
                h_str = f"H:{fmt_h(humidity)}"
                line1 = f"{t_str:<8}{h_str}"
                line2 = f"{food.upper()[:6]:<6}|{status_str[:8]}"

            elif screen == 1:
                # Line1: Moist:45.2%
                # Line2: HTR:ON  FAN:OFF
                line1 = f"Moist:{fmt_m(moisture)}"
                h_str = "ON " if heater == "ON" else "OFF"
                f_str = "ON " if fan    == "ON" else "OFF"
                line2 = f"HTR:{h_str}  FAN:{f_str}"

            else:
                # Line2: ETA / progress
                # Line2: AUTO|67% done
                if completed:
                    eta_str = "COMPLETE"
                elif eta is not None:
                    eta_str = f"ETA:{eta}min"
                else:
                    eta_str = "ETA:--min"
                line1 = f"{eta_str:<16}"
                line2 = f"{mode[:4]}|{prog:>3}% {'done' if completed else 'prog'}"

            _lcd_write(lcd, line1, line2)

        except Exception as e:
            log.error(f"LCDLoop error: {e}")

        # advance screen
        screen = (screen + 1) % 3
        _stop_event.wait(LCD_ROTATE_SECS)

    # ── FEAT-LCD-03 [v8.0.6]: clear display and show HALTED on shutdown ──
    try:
        _lcd_write(lcd, " RCEE SOLAR     ", "    HALTED      ")
        _stop_event.wait(1.5)
        lcd.backlight_enabled = False
        lcd.clear()
        lcd.close(clear=True)
        log.info("LCD closed.")
    except Exception as e:
        log.warning(f"LCD close error: {e}")
    log.info("LCDLoop stopped.")

# ─────────────────────────────────────────────────────────────────────────────
# SECURITY HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def login_required(f):
    @functools.wraps(f)
    def _d(*a,**kw): return redirect(url_for("login")) if "user" not in session else f(*a,**kw)
    return _d

def _check_rate_limit(ip:str,store:dict,limit:int=RATE_LIMIT_MAX,window:int=RATE_LIMIT_WINDOW)->bool:
    now=time.time()
    with _rate_lock:
        store[ip]=[t for t in store.get(ip,[]) if now-t<window]
        if len(store[ip])>=limit: return False
        store[ip].append(now)
        if len(store)>RATE_STORE_IP_CAP:
            excess=len(store)-RATE_STORE_IP_CAP
            for k in sorted(store,key=lambda k:store[k][0] if store[k] else float("inf"))[:excess]:
                del store[k]
        return True

def _generate_csrf()->str:
    if "_csrf_token" not in session: session["_csrf_token"]=secrets.token_hex(32)
    return session["_csrf_token"]

def _valid_csrf()->bool:
    tok=(request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token") or "")
    # ── FIX BUG-18 [LOW]: empty tok OR missing session token both return False ──
    if not tok or not session.get("_csrf_token"):
        return False
    return secrets.compare_digest(str(tok),str(session["_csrf_token"]))

def _snap()->dict:
    with _lock:
        s=dict(state); s["detected_classes"]=list(state["detected_classes"])
        s["unique_classes"]=list(state["unique_classes"])
    return s

# ─────────────────────────────────────────────────────────────────────────────
# FLASK APP
# ─────────────────────────────────────────────────────────────────────────────
_SECRET_KEY_FILE=BASE_DIR/"app_secret.key"
if _SECRET_KEY_FILE.exists(): SECRET_KEY=_SECRET_KEY_FILE.read_text().strip()
else: SECRET_KEY=secrets.token_hex(32); _SECRET_KEY_FILE.write_text(SECRET_KEY)

app=Flask(__name__)
app.secret_key=SECRET_KEY
app.config.update(SESSION_COOKIE_HTTPONLY=True,
                  # ── FIX BUG-15 [MEDIUM]: False because no TLS configured.
                  # DEPLOY NOTE: set up HTTPS (stunnel/nginx) and flip to True for production.
                  SESSION_COOKIE_SECURE=False,
                  SESSION_COOKIE_SAMESITE="Lax",PERMANENT_SESSION_LIFETIME=timedelta(minutes=10),
                  SESSION_REFRESH_EACH_REQUEST=True)

@app.context_processor
def _inject_globals():
    return {"csrf_token":_generate_csrf,"DETECTION_INTERVAL":DETECTION_INTERVAL,"FOOD_PROFILES":FOOD_PROFILES}

@app.before_request
def _auth_guard():
    # ── FIX BUG-19 [LOW]: /status exemption controlled by ALLOW_PUBLIC_STATUS env var ──
    exempt=["/login","/static"]
    if ALLOW_PUBLIC_STATUS: exempt.append("/status")
    if any(request.path.startswith(p) for p in exempt): return None
    if "user" not in session: return redirect(url_for("login"))

@app.after_request
def _security_headers(resp):
    resp.headers["X-Frame-Options"]="DENY"
    resp.headers["X-Content-Type-Options"]="nosniff"
    resp.headers["X-XSS-Protection"]="1; mode=block"
    resp.headers["Referrer-Policy"]="strict-origin-when-cross-origin"
    # ── FIX-CACHE-01 [HIGH]: Prevent desktop browsers (esp. Chrome) from serving
    #    stale cached JSON for /latest, /chart_data, /alerts, /sessions.
    #    Without this, Chrome can return cached GET responses and the dashboard
    #    appears frozen until the user manually refreshes. ──
    if resp.content_type and "json" in resp.content_type:
        resp.headers["Cache-Control"]="no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"]="no-cache"
    # ── FIX BUG-14 [MEDIUM] + FIX NEW-BUG-02 [HIGH] + FIX NEW-BUG-10 [LOW]:
    #    CSP corrected to include:
    #      - cdn.jsdelivr.net in script-src  (Chart.js is loaded from jsdelivr)
    #      - cdnjs.cloudflare.com in style-src (Font Awesome CSS from cdnjs)
    #      - cdnjs.cloudflare.com in font-src  (Font Awesome webfonts from cdnjs)
    #    Without these additions all 4 charts and all FA icons are blocked. ──
    resp.headers["Content-Security-Policy"]=(
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' cdn.jsdelivr.net cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline' cdnjs.cloudflare.com fonts.googleapis.com; "
        "img-src 'self' data:; "
        "font-src fonts.gstatic.com cdnjs.cloudflare.com"
    )
    return resp

# ─────────────────────────────────────────────────────────────────────────────
# LOGIN  [PATCH-3: login page with proper error handling]
# ─────────────────────────────────────────────────────────────────────────────
LOGIN_HTML=r"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Solar Dryer - Login</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#050810;--amber:#f59e0b}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);min-height:100vh;display:flex;align-items:center;justify-content:center;font-family:'Space Mono',monospace;position:relative;overflow:hidden}
body::before{content:'';position:fixed;width:60vw;height:60vw;top:-20vh;left:-15vw;background:radial-gradient(circle,rgba(245,158,11,0.04) 0%,transparent 70%);border-radius:50%}
.login-card{background:rgba(12,16,28,0.92);border:1px solid rgba(245,158,11,0.15);border-radius:14px;padding:44px 38px;max-width:400px;width:100%;color:#e6edf3;box-shadow:0 20px 60px rgba(0,0,0,.6);position:relative;z-index:1}
h1{text-align:center;font-family:'Orbitron',sans-serif;font-size:1.3rem;color:#fff;margin-bottom:4px;letter-spacing:.2em;font-weight:900}
.sub{text-align:center;color:#7d8590;font-size:.75rem;margin-bottom:30px}
.fc{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.12);color:#fff;border-radius:6px;padding:12px 14px;width:100%;font-family:'Space Mono',monospace;font-size:.82rem;outline:none}
.fc:focus{border-color:var(--amber)}
.fl{color:#7d8590;font-size:.65rem;text-transform:uppercase;letter-spacing:1.5px;margin-bottom:5px;display:block}
.mb{margin-bottom:16px}
.btn-login{width:100%;padding:13px;border:none;border-radius:6px;font-weight:900;background:linear-gradient(135deg,var(--amber),#d97706);color:#000;font-size:.8rem;margin-top:8px;cursor:pointer;font-family:'Orbitron',sans-serif;letter-spacing:2px}
.err{background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.25);color:#fca5a5;border-radius:6px;padding:9px 12px;font-size:.78rem;margin-bottom:14px}
.footer{text-align:center;color:#334;font-size:.62rem;margin-top:20px}
</style></head>
<body><div class="login-card">
<h1>Solar Dryer</h1>
<!-- ── FIX NEW-BUG-08 [LOW]: version string updated to v8.0.3 ── -->
<p class="sub">RCEE v8.0.6 &middot; Raspberry Pi 4</p>
{% if error %}<div class="err">{{ error }}</div>{% endif %}
<form method="POST">
<input type="hidden" name="_csrf_token" value="{{ csrf_token() }}">
<div class="mb"><label class="fl">Username</label><input type="text" name="username" class="fc" required autofocus autocomplete="username"></div>
<div class="mb"><label class="fl">Password</label><input type="password" name="password" class="fc" required autocomplete="current-password"></div>
<button type="submit" class="btn-login">SIGN IN</button>
</form>
<div class="footer">LAN Access Only &middot; RCEE Solar Dryer System</div>
</div></body></html>"""

@app.route("/login",methods=["GET","POST"])
def login():
    error=None
    if request.method=="POST":
        if not _valid_csrf(): error="Invalid request. Refresh and try again."
        else:
            ip=request.remote_addr or "unknown"
            if not _check_rate_limit(ip,_login_rate_store,LOGIN_RATE_MAX,LOGIN_RATE_WINDOW):
                error="Too many attempts. Wait 1 minute."
            else:
                uname=request.form.get("username","").strip()
                passwd=request.form.get("password","")
                if uname==AUTH_USERNAME and check_password_hash(AUTH_PASSWORD_HASH,passwd):
                    session.permanent=True; session["user"]=uname; session["role"]="admin"
                    log.info(f"Login OK: {uname} from {ip}")
                    return redirect(url_for("index"))
                error="Invalid username or password."
                log.warning(f"Login FAILED: {uname} from {ip}")
    return render_template_string(LOGIN_HTML,error=error)

@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("login"))

@app.route("/status")
def public_status():
    # ── FIX BUG-09 [HIGH]: single _lock acquisition — no TOCTOU gap between read and return ──
    with _lock:
        food=state["selected_food"]; nir_m=state["nir_moisture"]
        nir_i=state["nir_initial"]; drying=state["drying_active"]
        p=FOOD_PROFILES.get(food,{}); tgt=p.get("target_moisture",0)
        progress=0
        if drying and nir_i and nir_m:
            rng=nir_i-tgt
            progress=round(min(100,max(0,((nir_i-nir_m)/rng)*100)),1) if rng>0 else 0
        return jsonify({"drying_active":drying,"selected_food":food,"nir_moisture":nir_m,
                        "drying_progress":progress,"heater_status":state["heater_status"],
                        "fan_status":state["fan_status"],"system_status":state["system_status"]})

# ─────────────────────────────────────────────────────────────────────────────
# DATA ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/")
@login_required
def index():
    s=_snap(); return render_template_string(HTML_TEMPLATE,**s,food_profiles=FOOD_PROFILES)

@app.route("/latest")
@login_required
def latest():
    s=_snap()
    return jsonify({k:s[k] for k in [
        "system_status","temperature","humidity","heater_status","fan_status","control_mode",
        "climate_updated","sensor_ok","nir_moisture","nir_updated","nir_ok","nir_water_index","nir_initial",
        "nir_drying_rate","nir_remaining_min","nir_completed","selected_food","drying_active",
        "drying_started","ai_status","model_loaded","camera_online","count","ai_image",
        "ai_timestamp","heater_on_secs","fan_on_secs","elapsed_secs","yolo_no_product","yolo_abnormal",
    ]+["unique_classes"]} | {"detected_classes":s["unique_classes"],"food_profiles":FOOD_PROFILES})

@app.route("/chart_data")
@login_required
def get_chart_data():
    with _chart_lock:
        return jsonify({k:list(chart_data[k]) for k in chart_data})

@app.route("/alerts")
@login_required
def get_alerts():
    with _alert_lock: return jsonify(list(reversed(_alerts[-50:])))

@app.route("/sessions")
@login_required
def get_sessions():
    try:
        if SESSIONS_FILE.exists():
            with open(SESSIONS_FILE) as f: return jsonify(json.load(f)[:10])
        return jsonify([])
    except Exception as e: log.warning(f"Sessions: {e}"); return jsonify([])

@app.route("/logs/csv")
@login_required
def download_csv():
    return send_from_directory(str(BASE_DIR),"data_log.csv",as_attachment=True,download_name="solar_dryer_log.csv")

# ── FIX-NIR-DIAG [HIGH]: live sensor diagnostic endpoint ──
@app.route("/nir_debug")
@login_required
def nir_debug():
    """Hit /nir_debug in your browser to see raw AS7263 sensor data + reflectance."""
    info = {"sensor_available": _NIR_AVAILABLE, "baseline_loaded": _nir_baseline is not None}
    if _NIR_AVAILABLE and _nir_sensor is not None:
        try:
            ch = _nir_sensor.read_channels()
            total = sum(ch.values())
            info["channels"] = {k: round(v, 2) for k, v in ch.items()}
            info["total"] = round(total, 2)
            if _nir_baseline and "R_610nm" in _nir_baseline:
                refl = {k: round(ch[k] / max(0.01, _nir_baseline[k]), 4)
                        for k in ch if k in _nir_baseline}
                refl_R = refl.get("R_610nm", 1)
                refl_U = refl.get("U_760nm", 1)
                refl_V = refl.get("V_810nm", 1)
                avg_water = (refl_U + refl_V) / 2.0
                absorption = max(0.0, 1.0 - (avg_water / max(0.001, refl_R)))
                scale = float(os.environ.get("NIR_SCALE_MAX", "0.70"))
                pct = min(100.0, (absorption / max(0.01, scale)) * 100.0)
                info["reflectance"] = refl
                info["absorption"] = round(absorption, 4)
                info["moisture_pct"] = round(pct, 1)
                info["baseline"] = _nir_baseline
            else:
                info["hint"] = "No baseline! Hit /nir_calibrate with sensor pointing at open air."
        except Exception as e:
            info["error"] = str(e)
    else:
        info["message"] = "AS7263 sensor not detected on I2C bus."
    with _lock:
        info["state_nir_moisture"] = state["nir_moisture"]
        info["state_nir_water_index"] = state["nir_water_index"]
    return jsonify(info)

@app.route("/nir_calibrate", methods=["GET", "POST"])
@login_required
def nir_calibrate():
    """GET: show instructions. POST: take air baseline readings and save."""
    if not _NIR_AVAILABLE or _nir_sensor is None:
        return jsonify({"error": "AS7263 sensor not available"}), 503
    if request.method == "GET":
        return jsonify({
            "instructions": "Point the sensor at OPEN AIR (no sample), then POST to this URL.",
            "baseline_exists": _nir_baseline is not None,
            "current_baseline": _nir_baseline
        })
    # POST — take baseline
    try:
        baseline = _nir_sensor.calibrate_baseline(n_samples=5)
        _save_nir_baseline(baseline)
        return jsonify({"status": "ok", "message": "Baseline saved!", "baseline": baseline})
    except Exception as e:
        return jsonify({"error": f"Calibration failed: {e}"}), 500

@app.route("/results/<path:filename>")
@login_required
def serve_result(filename): return send_from_directory(str(RESULT_FOLDER),filename)

@app.route("/video_feed")
@login_required
def video_feed():
    # ── FIX NEW-BUG-06 [MEDIUM]: cap concurrent MJPEG connections to prevent Waitress
    #    thread exhaustion that would block safety-critical API calls like /stop_drying ──
    global _video_clients
    with _video_clients_lock:
        if _video_clients >= MAX_VIDEO_CLIENTS:
            return jsonify({"error": "Too many video clients. Try again later."}), 503
        _video_clients += 1

    def _stream_with_cleanup():
        # ── FIX NEW-BUG-06 [MEDIUM]: always decrement counter when stream ends/client disconnects ──
        global _video_clients
        try:
            yield from _generate_stream()
        finally:
            with _video_clients_lock:
                _video_clients = max(0, _video_clients - 1)

    return Response(_stream_with_cleanup(), mimetype="multipart/x-mixed-replace; boundary=frame")

# ─────────────────────────────────────────────────────────────────────────────
# CONTROL ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/set_mode",methods=["POST"])
@login_required
def set_mode():
    if not _valid_csrf(): return jsonify({"error":"CSRF invalid"}),403
    ip=request.remote_addr or "unknown"
    if not _check_rate_limit(ip,_rate_store): return jsonify({"error":"Rate limit"}),429
    mode=request.form.get("mode","").upper()
    if mode not in ("AUTO","MANUAL"): return jsonify({"error":"Invalid mode"}),400
    with _lock:
        state["control_mode"]=mode; state["heater_status"]="OFF"; state["fan_status"]="OFF"
        if mode=="MANUAL": state["manual_last_action"]=time.monotonic()
    _relays_off_immediate()  # ── FIX BUG-11 [MEDIUM]: sleep(RELAY_SETTLE_SECS) removed; settle in climate_loop ──
    return jsonify({"status":"ok","control_mode":mode})

@app.route("/control_device",methods=["POST"])
@login_required
def control_device():
    if not _valid_csrf(): return jsonify({"error":"CSRF invalid"}),403
    ip=request.remote_addr or "unknown"
    if not _check_rate_limit(ip,_rate_store): return jsonify({"error":"Rate limit"}),429
    global _last_relay_toggle
    now=time.monotonic()
    # ── FIX BUG-01 [CRITICAL]: use _lock (not _relay_lock) so all relay state shares one mutex ──
    device=request.form.get("device","").lower(); value=request.form.get("state","").upper()
    if device not in ("heater","fan") or value not in ("ON","OFF"):
        return jsonify({"error":"Invalid device/state"}),400
    # ── FIX BUG-02 [CRITICAL]: capture desired GPIO states inside lock, write outside ──
    # ── FIX MANUAL-01 [CRITICAL]: capture BOTH relay GPIO states, not just the
    #    requested device. When heater ON forces fan_status="OFF" (mutual exclusion),
    #    the old code only wrote the heater GPIO — the fan GPIO stayed HIGH for up to
    #    3 seconds until the next climate_loop tick. Now both pins are always synced. ──
    want_heater=False; want_fan=False
    with _lock:
        if now-_last_relay_toggle<RELAY_COOLDOWN_SECS:
            rem=RELAY_COOLDOWN_SECS-(now-_last_relay_toggle)
            return jsonify({"error":f"Cooldown. Wait {rem:.1f}s"}),429
        _last_relay_toggle=now   # update while holding _lock (BUG-01 fix)
        if state["control_mode"]!="MANUAL": return jsonify({"error":"Switch to MANUAL first"}),409
        if device=="heater":
            state["heater_status"]=value
            if value=="ON": state["fan_status"]="OFF"
        else:
            state["fan_status"]=value
            if value=="ON": state["heater_status"]="OFF"
        state["manual_last_action"]=time.monotonic()
        # ── FIX MANUAL-01: snapshot BOTH states after all mutations ──
        want_heater=(state["heater_status"]=="ON")
        want_fan=(state["fan_status"]=="ON")
    # GPIO writes OUTSIDE _lock (BUG-02 fix) — BOTH pins always written (MANUAL-01 fix)
    _gpio_write(HEATER_PIN, want_heater)
    _gpio_write(FAN_PIN, want_fan)
    return jsonify({"status":"ok"})

@app.route("/start_drying",methods=["POST"])
@login_required
def start_drying():
    if not _valid_csrf(): return jsonify({"error":"CSRF invalid"}),403
    if not _check_rate_limit(request.remote_addr or "unknown",_rate_store):
        return jsonify({"error":"Rate limit"}),429
    with _lock:
        state.update({"drying_active":True,"drying_started":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                      "drying_start_mono":time.monotonic(),"nir_initial":None,"nir_completed":False,
                      "nir_drying_rate":None,"nir_remaining_min":None,"nir_last_predict":0.0,
                      "heater_on_secs":0.0,"fan_on_secs":0.0,"elapsed_secs":0.0,
                      # ── FIX NEW-BUG-03 [HIGH]: anchor _last_usage_tick at session start so
                      #    the first climate_loop tick does not add the entire idle gap to
                      #    elapsed_secs, corrupting session time and energy records ──
                      "_last_usage_tick":time.monotonic()})
        food=state["selected_food"]
    # ── FIX-AUDIT-03 [MEDIUM]: reset NIR EMA warmup on new session. Without this,
    #    _prev_nir_moisture carries stale data from the previous session (possibly a
    #    different food or moisture level), biasing the EMA for the first ~10 reads.
    #    _nir_read_count reset re-enables the 3-read raw warmup phase. ──
    global _prev_nir_moisture, _nir_read_count
    with _nir_lock:
        _prev_nir_moisture = None
        _nir_read_count = 0
    log.info(f"Drying STARTED for '{food}'.")
    return jsonify({"status":"ok","message":f"Drying started for {food}"})

@app.route("/stop_drying",methods=["POST"])
@login_required
def stop_drying():
    if not _valid_csrf(): return jsonify({"error":"CSRF invalid"}),403
    if not _check_rate_limit(request.remote_addr or "unknown",_rate_store):
        return jsonify({"error":"Rate limit"}),429
    _relays_off_immediate()
    with _lock:
        sess={"food":state["selected_food"],"started":state.get("drying_started",""),
              "stopped":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
              "initial_moisture":state.get("nir_initial"),"final_moisture":state.get("nir_moisture"),
              "completed":state.get("nir_completed",False),
              "heater_wh":round((state["heater_on_secs"]/3600)*500,2),
              "fan_wh":round((state["fan_on_secs"]/3600)*50,2),
              "elapsed_min":round(state["elapsed_secs"]/60,1)}
        # ── FIX BUG-07 [HIGH]: clear all stale NIR fields so UI resets cleanly ──
        state.update({"drying_active":False,"drying_started":None,
                      "heater_status":"OFF","fan_status":"OFF",
                      "nir_initial":None,"nir_drying_rate":None,
                      "nir_remaining_min":None,"nir_completed":False,"elapsed_secs":0.0})
    try:
        # ── FIX BUG-12 [MEDIUM]: _sessions_lock + atomic os.replace() prevents data loss ──
        with _sessions_lock:
            existing=[]
            if SESSIONS_FILE.exists():
                with open(SESSIONS_FILE) as f: existing=json.load(f)
            existing.insert(0,sess)
            tmp=SESSIONS_FILE.with_suffix(".tmp")
            with open(tmp,"w") as ft: json.dump(existing[:50],ft,indent=2)
            os.replace(tmp,SESSIONS_FILE)  # atomic rename — no partial-write corruption
    except Exception as e: log.warning(f"Session log: {e}")
    return jsonify({"status":"ok"})

@app.route("/select_food",methods=["POST"])
@login_required
def select_food():
    if not _valid_csrf(): return jsonify({"error":"CSRF invalid"}),403
    if not _check_rate_limit(request.remote_addr or "unknown",_rate_store):
        return jsonify({"error":"Rate limit"}),429
    food=request.form.get("food","").lower().strip()
    if food not in FOOD_PROFILES:
        return jsonify({"error":f"Unknown food. Valid: {list(FOOD_PROFILES)}"}),400
    with _lock:
        if state["drying_active"]: return jsonify({"error":"Cannot change profile while drying"}),409
        state["selected_food"]=food; state["heater_status"]="OFF"; state["fan_status"]="OFF"
    _relays_off_immediate()  # ── FIX BUG-11 [MEDIUM]: sleep(RELAY_SETTLE_SECS) removed ──
    return jsonify({"status":"ok","selected_food":food,"profile":FOOD_PROFILES[food]})

@app.route("/detect_now",methods=["POST"])
@login_required
def detect_now():
    if not _valid_csrf(): return jsonify({"error":"CSRF invalid"}),403
    if not _check_rate_limit(request.remote_addr or "unknown",_rate_store):
        return jsonify({"error":"Rate limit"}),429
    _detect_now_event.set()
    return jsonify({"status":"ok"})

# ─────────────────────────────────────────────────────────────────────────────
# STARTUP & SHUTDOWN
# ─────────────────────────────────────────────────────────────────────────────
def startup():
    log.info("="*65)
    # ── FIX NEW-BUG-08 [LOW]: version string updated to v8.0.3 ──
    log.info("RCEE Solar Dryer v8.0.6 - STARTUP")
    log.info(f"  Foods : {', '.join(FOOD_PROFILES.keys())}")
    log.info(f"  Port  : {SERVER_PORT}")
    log.info(f"  GPIO  : {'Available' if _GPIO_AVAILABLE else 'Simulated'}")
    log.info(f"  DHT11 : {'Available' if _DHT_AVAILABLE else 'Simulated'}")
    log.info(f"  NIR   : {'Available' if _NIR_AVAILABLE else 'Simulated'}")
    log.info(f"  YOLO  : {'Available' if _YOLO_IMPORTABLE else 'Disabled'}")
    log.info(f"  LCD   : {'Available (0x' + format(LCD_I2C_ADDR, '02X') + ')' if _LCD_IMPORTABLE else 'Disabled (pip install RPLCD)'}")
    log.info("="*65)
    _relays_off_immediate(); _init_csv(); _load_model()
    cam_ok=_init_camera()
    with _lock: state["camera_online"]=cam_ok; _update_system_status()
    _bg_threads.clear()
    for name,target in [("ClimateLoop",climate_loop),("NIRLoop",nir_loop),
                         ("DetectionLoop",detection_loop),("CSVLoggingLoop",csv_logging_loop),
                         ("MemoryMonitor",memory_monitor_loop),
                         # ── FEAT-LCD-01 [v8.0.6]: LCD display loop ──
                         ("LCDLoop",lcd_loop)]:
        t=threading.Thread(target=target,name=name,daemon=True); t.start(); _bg_threads.append(t)
        log.info(f"  + {name} started.")
    log.info("Startup complete.")

def shutdown():
    log.info("Shutdown initiated...")
    _stop_event.set(); _detect_now_event.set()
    for t in _bg_threads:
        t.join(timeout=3.0)
        if t.is_alive(): log.warning(f"Thread {t.name} did not exit.")
    if _DHT_AVAILABLE and _dht_sensor is not None:
        try: _dht_sensor.exit()
        except: pass
    _release_camera()
    if _GPIO_AVAILABLE:
        try: GPIO.output(HEATER_PIN,GPIO.LOW); GPIO.output(FAN_PIN,GPIO.LOW); GPIO.cleanup()
        except Exception as e: log.warning(f"GPIO cleanup: {e}")
    log.info("Shutdown complete.")

# ─────────────────────────────────────────────────────────────────────────────
# HTML TEMPLATE (v8.0.6)
# Key frontend patches:
#   PATCH-5: Summary box resets properly when drying stops
#   PATCH-6: Moisture target line length kept in sync
#   PATCH-4: Speech queue cleared on drying halt
# ─────────────────────────────────────────────────────────────────────────────
HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<!-- ── FIX NEW-BUG-08 [LOW]: version string updated to v8.0.3 ── -->
<title>RCEE Solar Dryer v8.0.6 - Mission Control</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=DM+Sans:wght@400;500;700&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
<style>
:root{--bg:#050810;--card:rgba(12,16,28,0.8);--b:rgba(255,255,255,0.06);--b-amber:rgba(245,158,11,0.18);--amber:#f59e0b;--amber-glow:rgba(245,158,11,0.25);--teal:#06b6d4;--green:#22c55e;--red:#ef4444;--purple:#a78bfa;--tp:#e6edf3;--tm:#7d8590;--font-hero:'Orbitron',sans-serif;--font-mono:'Space Mono',monospace;--font-ui:'DM Sans',sans-serif;--shadow:0 4px 24px rgba(0,0,0,0.5);--shadow-glow:0 0 24px var(--amber-glow);--radius:10px}
*{box-sizing:border-box;margin:0;padding:0}
body{background-color:var(--bg);color:var(--tp);font-family:var(--font-ui);min-height:100vh;overflow-x:hidden}
::-webkit-scrollbar{width:5px}::-webkit-scrollbar-track{background:var(--bg)}::-webkit-scrollbar-thumb{background:var(--tm);border-radius:4px}
body::before,body::after{content:'';position:fixed;border-radius:50%;pointer-events:none;z-index:0}
body::before{width:60vw;height:60vw;top:-20vh;left:-15vw;background:radial-gradient(circle,rgba(245,158,11,0.04) 0%,transparent 70%)}
body::after{width:50vw;height:50vw;bottom:-15vh;right:-10vw;background:radial-gradient(circle,rgba(6,182,212,0.03) 0%,transparent 70%)}
@keyframes pulseGreen{0%{box-shadow:0 0 0 0 rgba(34,197,94,0.5)}70%{box-shadow:0 0 0 8px rgba(34,197,94,0)}100%{box-shadow:0 0 0 0 rgba(34,197,94,0)}}
@keyframes breath{0%,100%{opacity:1}50%{opacity:.5}}
@keyframes spinSlow{to{transform:rotate(360deg)}}
@keyframes shimmer{0%{transform:translateX(-100%)}100%{transform:translateX(100%)}}
@keyframes slideInRight{from{transform:translateX(120%);opacity:0}to{transform:translateX(0);opacity:1}}
@keyframes scanLine{0%{transform:translateX(-100%)}100%{transform:translateX(200%)}}
.page{max-width:1440px;margin:0 auto;padding:24px 20px 90px;position:relative;z-index:1}
.section-label{font-family:var(--font-hero);font-size:.72rem;font-weight:700;letter-spacing:2.5px;text-transform:uppercase;color:var(--amber);margin-bottom:18px;padding-bottom:10px;border-bottom:1px solid var(--b-amber);padding-left:12px;display:flex;align-items:center;gap:10px;position:relative}
.section-label::before{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(180deg,var(--amber),transparent);border-radius:2px}
.mono{font-family:var(--font-mono);font-variant-numeric:tabular-nums}
.hero-num{font-family:var(--font-hero);font-variant-numeric:tabular-nums}
.navbar{background:rgba(5,8,16,0.88);backdrop-filter:blur(20px);border-bottom:1px solid var(--b-amber);padding:14px 24px;position:sticky;top:0;z-index:1000;display:flex;align-items:center;justify-content:space-between;overflow:hidden}
.navbar::after{content:'';position:absolute;bottom:0;left:0;width:40%;height:1px;background:linear-gradient(90deg,var(--amber),transparent);animation:scanLine 4s linear infinite}
.navbar-brand{font-family:var(--font-hero);font-size:.9rem;font-weight:900;color:var(--tp);text-decoration:none;display:flex;align-items:center;gap:12px;letter-spacing:.25em}
.navbar-brand i{color:var(--amber)}
.version-badge{font-family:var(--font-mono);font-size:.58rem;background:rgba(245,158,11,0.1);color:var(--amber);padding:2px 7px;border-radius:4px;border:1px solid rgba(245,158,11,0.2)}
.patch-badge{font-family:var(--font-mono);font-size:.55rem;background:rgba(34,197,94,0.1);color:var(--green);padding:2px 7px;border-radius:4px;border:1px solid rgba(34,197,94,0.25)}
.nav-right{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.status-badge{display:flex;align-items:center;gap:8px;font-family:var(--font-mono);font-size:.68rem;font-weight:700;padding:6px 14px;border-radius:20px;background:rgba(255,255,255,0.03);border:1px solid var(--b)}
.dot{width:8px;height:8px;border-radius:50%}
.sb-running .dot{background:var(--green);animation:pulseGreen 2s infinite}
.sb-error .dot{background:var(--red);animation:breath .6s infinite}
.sb-degraded .dot{background:var(--amber);animation:breath 2s infinite}
.sb-starting .dot{background:var(--teal);animation:breath 1.5s infinite}
.clock{font-family:var(--font-mono);font-size:.82rem;color:var(--teal)}
.conn-indicator{font-size:.7rem;color:var(--green)}
.conn-error{color:var(--red)!important;animation:breath 1s infinite}
.logout-btn{background:transparent;border:1px solid var(--b);color:var(--tp);font-size:.72rem;padding:6px 12px;border-radius:4px;cursor:pointer;text-decoration:none;font-family:var(--font-mono)}
#sys-health-bar{background:rgba(5,8,16,0.85);backdrop-filter:blur(10px);border-bottom:1px solid var(--b);padding:8px 24px;display:flex;gap:10px;flex-wrap:wrap;justify-content:center;position:relative;z-index:1}
.health-pill{font-family:var(--font-mono);font-size:.65rem;font-weight:700;background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.06);padding:5px 12px;border-radius:14px;display:flex;align-items:center;gap:7px;transition:border-color .4s}
.health-pill.fault{border-color:rgba(239,68,68,0.4);background:rgba(239,68,68,0.05)}
.hp-dot{width:6px;height:6px;border-radius:50%;transition:background .4s}
.card-glass{background:var(--card);border:1px solid var(--b);border-radius:var(--radius);box-shadow:var(--shadow);padding:22px;position:relative;transition:all .3s ease}
.food-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:20px;margin-bottom:36px}
.food-card{background:var(--card);border:1px solid rgba(255,255,255,0.06);border-radius:var(--radius);padding:22px;text-align:center;cursor:pointer;position:relative;overflow:hidden;transition:transform .4s ease,border-color .4s,box-shadow .4s}
.food-card::before{content:'';position:absolute;top:0;left:0;width:100%;height:4px;background:var(--card-color,var(--tm))}
.food-card:hover:not(.locked){border-color:rgba(255,255,255,0.15);transform:translateY(-4px)}
.food-card.selected{border-color:var(--amber);box-shadow:var(--shadow-glow);transform:translateY(-4px)}
.food-card.locked{opacity:.45;cursor:not-allowed;filter:grayscale(.5)}
.food-emoji{font-size:2.5rem;display:block;margin-bottom:12px}
.food-name{font-family:var(--font-hero);font-size:.82rem;font-weight:700;color:#fff;margin-bottom:4px;letter-spacing:2px}
.food-desc{font-size:.7rem;color:var(--tm);margin-bottom:14px;min-height:28px}
.food-meta{display:flex;justify-content:center;gap:8px;font-size:.63rem;font-family:var(--font-mono)}
.food-chip{background:rgba(0,0,0,0.4);padding:3px 7px;border-radius:4px;border:1px solid rgba(255,255,255,0.04)}
.metric-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:20px;margin-bottom:36px}
.metric-card{text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:170px}
.metric-label{font-family:var(--font-mono);font-size:.65rem;color:var(--tm);text-transform:uppercase;letter-spacing:1.5px;margin-bottom:12px}
.metric-value-wrap{display:flex;align-items:baseline;gap:6px}
.metric-value{font-family:var(--font-hero);font-size:3rem;font-weight:900;line-height:1;transition:color .6s ease}
.metric-unit{font-family:var(--font-mono);font-size:.82rem;color:var(--tm)}
.sparkline{width:100%;height:26px;margin-top:12px}
.gauge-wrap{position:relative;width:130px;height:80px;margin-top:10px}
.gauge-wrap svg{width:100%;height:100%}
.gauge-bg{fill:none;stroke:rgba(255,255,255,0.08);stroke-width:8;stroke-linecap:round}
.gauge-fill{fill:none;stroke-width:8;stroke-linecap:round;transition:stroke-dashoffset .8s ease,stroke .4s}
.gauge-needle{position:absolute;bottom:4px;left:50%;width:2px;height:46px;background:var(--tp);transform-origin:bottom center;transition:transform .8s ease;border-radius:1px}
.gauge-val{position:absolute;bottom:-18px;left:50%;transform:translateX(-50%);font-family:var(--font-hero);font-size:.95rem;font-weight:700}
.drying-panel{margin-bottom:36px}
.drying-header{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:16px;margin-bottom:20px}
.drying-status-badge{display:inline-flex;align-items:center;gap:8px;font-family:var(--font-hero);padding:8px 18px;border-radius:4px;font-size:.7rem;font-weight:700;letter-spacing:2px}
.dsb-active{background:rgba(34,197,94,0.1);color:var(--green);border:1px solid rgba(34,197,94,0.4)}
.dsb-stopped{background:rgba(255,255,255,0.03);color:var(--tm);border:1px solid var(--b)}
.timer-display{font-family:var(--font-hero);font-size:2rem;font-weight:900;color:var(--amber);margin-top:8px;letter-spacing:3px}
.action-btns{display:flex;gap:12px;flex-wrap:wrap}
.btn-ind{font-family:var(--font-hero);font-size:.68rem;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;padding:10px 20px;border-radius:4px;cursor:pointer;display:inline-flex;align-items:center;gap:8px;transition:all .2s;border:1px solid transparent}
.btn-ind:disabled{opacity:.4;cursor:not-allowed}
.btn-start{background:rgba(34,197,94,0.1);color:var(--green);border-color:rgba(34,197,94,0.3)}
.btn-start:hover:not(:disabled){background:rgba(34,197,94,0.18);box-shadow:0 0 18px rgba(34,197,94,0.25)}
.btn-stop{background:rgba(239,68,68,0.1);color:var(--red);border-color:rgba(239,68,68,0.3)}
.nir-stats-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:14px;background:rgba(0,0,0,0.3);padding:16px;border-radius:8px;border-left:3px solid var(--teal)}
.n-stat{display:flex;flex-direction:column;gap:4px}
.n-lbl{font-size:.62rem;color:var(--tm);text-transform:uppercase;font-family:var(--font-mono)}
.n-val{font-family:var(--font-hero);font-size:1.05rem;color:#fff;font-weight:700}
.live-summary-box{background:rgba(0,0,0,0.3);border:1px solid var(--b-amber);border-radius:8px;padding:16px;margin-top:18px;display:grid;grid-template-columns:1fr 1fr;gap:16px;transition:opacity .4s ease}
.sum-item{display:flex;flex-direction:column;gap:4px;margin-top:10px}
.sum-lbl{font-family:var(--font-mono);font-size:.62rem;color:var(--tm);text-transform:uppercase;letter-spacing:1px}
.sum-val{font-family:var(--font-hero);font-size:.95rem;font-weight:700}
.prog-bar-container{width:100%;height:10px;background:rgba(255,255,255,0.06);border-radius:5px;overflow:hidden;margin-top:18px;position:relative}
.prog-bar-fill{height:100%;background:linear-gradient(90deg,var(--amber),var(--green));width:0%;transition:width 1s ease;position:relative;border-radius:5px}
.prog-bar-fill::after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,transparent,rgba(255,255,255,0.3),transparent);animation:shimmer 2s infinite}
.ctrl-grid{display:grid;grid-template-columns:1fr 1.5fr;gap:24px;margin-bottom:36px}
@media(max-width:900px){.ctrl-grid{grid-template-columns:1fr}}
.mode-toggle{display:flex;background:rgba(0,0,0,0.4);border-radius:6px;padding:4px;margin-bottom:18px}
.m-btn{flex:1;padding:10px;font-family:var(--font-hero);font-size:.68rem;font-weight:700;letter-spacing:1.5px;cursor:pointer;border-radius:4px;color:var(--tm);border:none;background:transparent}
.m-btn.active{background:rgba(18,24,40,0.92);color:var(--amber)}
.mode-desc-box{font-size:.75rem;color:var(--tm);font-family:var(--font-mono);background:rgba(245,158,11,0.03);padding:12px;border-radius:4px;border-left:2px solid rgba(245,158,11,0.3);margin-bottom:18px}
.manual-grid{display:none;grid-template-columns:1fr 1fr;gap:10px}
.manual-grid.show{display:grid}
.rb{padding:11px;border:1px solid rgba(255,255,255,0.08);border-radius:4px;background:rgba(0,0,0,0.2);color:var(--tp);cursor:pointer;font-family:var(--font-mono);font-size:.75rem;transition:background .2s}
.relay-status-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.relay-card{background:rgba(0,0,0,0.2);border:1px solid rgba(255,255,255,0.04);border-radius:8px;padding:20px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;transition:all .5s}
.relay-card.on.heater{border-color:rgba(245,158,11,0.4)}
.relay-card.on.fan{border-color:rgba(6,182,212,0.4)}
.rc-icon{font-size:2rem;color:var(--tm);transition:color .5s}
.relay-card.on.heater .rc-icon{color:var(--amber);text-shadow:0 0 16px var(--amber)}
.relay-card.on.fan .rc-icon{color:var(--teal);animation:spinSlow 2s linear infinite}
.rc-lbl{font-family:var(--font-hero);font-size:1rem;font-weight:700;letter-spacing:1px}
.rc-meta{font-size:.68rem;color:var(--tm);font-family:var(--font-mono)}
.cam-ai-grid{display:grid;grid-template-columns:1.5fr 1fr;gap:24px;margin-bottom:36px}
@media(max-width:992px){.cam-ai-grid{grid-template-columns:1fr}}
.cam-wrapper{position:relative;background:#000;border-radius:8px;overflow:hidden;aspect-ratio:4/3;border:1px solid rgba(255,255,255,0.08)}
.cam-wrapper img{width:100%;height:100%;object-fit:contain}
.cam-overlay{position:absolute;bottom:0;left:0;right:0;padding:10px;background:linear-gradient(0deg,rgba(0,0,0,.85),transparent);display:flex;justify-content:space-between;align-items:flex-end}
.cam-fps{font-family:var(--font-mono);font-size:.62rem;color:var(--green)}
.fs-btn{position:absolute;top:8px;right:8px;background:rgba(0,0,0,.5);color:#fff;border:none;padding:5px 7px;border-radius:4px;cursor:pointer;z-index:5}
.ai-panel{display:flex;flex-direction:column;gap:12px}
.ai-stat-row{display:flex;justify-content:space-between;background:rgba(0,0,0,0.3);padding:11px 13px;border-radius:4px;font-family:var(--font-mono);font-size:.75rem}
.ai-pills{display:flex;flex-wrap:wrap;gap:7px;min-height:26px}
.det-pill{font-size:.65rem;font-family:var(--font-mono);padding:3px 9px;border-radius:12px;background:rgba(6,182,212,0.08);color:var(--teal);border:1px solid rgba(6,182,212,0.2)}
.ai-warning{background:rgba(239,68,68,0.1);color:var(--red);border-left:3px solid var(--red);padding:9px 13px;font-size:.75rem;font-family:var(--font-mono);display:none}
.ai-warning.show{display:block;animation:breath 2s infinite}
.ai-warning.orange{background:rgba(245,158,11,0.08);color:var(--amber);border-color:var(--amber)}
.ai-result-box{flex-grow:1;background:#000;border-radius:8px;border:1px dashed rgba(255,255,255,0.1);display:flex;align-items:center;justify-content:center;overflow:hidden;min-height:130px}
.ai-result-box img{width:100%;height:100%;object-fit:contain}
.charts-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px;margin-bottom:36px}
.chart-box{height:190px;position:relative;margin-top:10px}
.chart-dl{position:absolute;top:-28px;right:0;background:none;border:none;color:var(--tm);cursor:pointer;font-size:.82rem}
.session-table{width:100%;border-collapse:collapse;margin-top:10px}
.session-table th{font-family:var(--font-mono);font-size:.58rem;text-transform:uppercase;letter-spacing:1px;color:var(--tm);padding:6px 5px;text-align:left;border-bottom:1px solid var(--b)}
.alert-chevron{transition:transform .3s}
.alert-chevron.collapsed{transform:rotate(-90deg)}
.toast-wrap{position:fixed;bottom:20px;right:20px;display:flex;flex-direction:column;gap:10px;z-index:9999}
.toast-item{background:rgba(5,8,16,0.95);border:1px solid var(--b);border-radius:6px;padding:11px 14px;font-size:.8rem;color:var(--tp);display:flex;align-items:center;gap:10px;min-width:240px;cursor:pointer;box-shadow:0 4px 16px rgba(0,0,0,.5);animation:slideInRight .3s cubic-bezier(.34,1.56,.64,1) forwards;position:relative;overflow:hidden}
.t-ok{border-left:4px solid var(--green)}.t-err{border-left:4px solid var(--red)}.t-info{border-left:4px solid var(--amber)}
@media(max-width:640px){.metric-value{font-size:2.2rem}.timer-display{font-size:1.5rem}.navbar-brand{font-size:.68rem;letter-spacing:.1em}}
</style>
</head>
<body>
<nav class="navbar">
  <a class="navbar-brand" href="#"><i class="fa-solid fa-satellite-dish"></i> RCEE SOLAR DRYER <span class="version-badge">v8.0.6</span> <span class="patch-badge">QA-PATCHED</span></a>
  <div class="nav-right">
    <div class="status-badge sb-{{ system_status }}" id="sys-badge"><div class="dot"></div><span id="sys-badge-txt">{{ system_status|upper }}</span></div>
    <div class="clock mono" id="clock">--/--/---- --:--:--</div>
    <div class="conn-indicator" id="conn-ind"><i class="fa-solid fa-wifi"></i></div>
    <a href="/logout" class="logout-btn"><i class="fa-solid fa-power-off"></i></a>
  </div>
</nav>
<div id="sys-health-bar">
  <div class="health-pill {% if system_status=='error' %}fault{% endif %}" id="hp-sys"><div class="hp-dot" style="background:{% if system_status=='running' %}var(--green){% elif system_status=='error' %}var(--red){% else %}var(--amber){% endif %}"></div>SYS: <span id="sys-health-lbl">{{ system_status|upper }}</span></div>
  <div class="health-pill {% if not sensor_ok %}fault{% endif %}" id="hp-sen"><div class="hp-dot" style="background:{{ 'var(--green)' if sensor_ok else 'var(--red)' }}"></div>DHT: <span id="sys-sensor-lbl">{{ 'OK' if sensor_ok else 'FAULT' }}</span></div>
  <div class="health-pill {% if not camera_online %}fault{% endif %}" id="hp-cam"><div class="hp-dot" style="background:{{ 'var(--green)' if camera_online else 'var(--red)' }}"></div>CAM: <span id="sys-cam-lbl">{{ 'ONLINE' if camera_online else 'OFFLINE' }}</span></div>
  <div class="health-pill" id="hp-ai"><div class="hp-dot" style="background:{{ 'var(--green)' if ai_status=='ok' else 'var(--amber)' }}"></div>AI: <span id="sys-ai-lbl">{{ ai_status|upper }}</span></div>
  <!-- ── FIX-NIR-SIM-03 [MEDIUM]: pill uses fault class + red dot + red label when no hardware ── -->
  <div class="health-pill {% if not nir_ok %}fault{% endif %}" id="hp-nir"><div class="hp-dot" style="background:{{ 'var(--green)' if nir_ok else 'var(--red)' }}"></div>NIR: <span id="sys-nir-lbl" style="color:{{ 'inherit' if nir_ok else 'var(--red)' }}">{{ 'OK' if nir_ok else 'NO SENSOR' }}</span></div>
</div>
<div class="page">
  <div class="section-label"><i class="fa-solid fa-seedling"></i> ACTIVE PROFILE</div>
  <div class="food-grid" id="food-grid">
    {% for key, p in food_profiles.items() %}
    <div class="food-card {% if key==selected_food %}selected{% endif %} {% if drying_active %}locked{% endif %}" id="fcard-{{ key }}" style="--card-color:{{ p.color }}" onclick="selectFood('{{ key }}')">
      {% if key==selected_food %}<i class="fa-solid fa-circle-check" style="position:absolute;top:10px;right:10px;color:var(--amber)"></i>{% endif %}
      <span class="food-emoji">{{ p.emoji }}</span>
      <div class="food-name">{{ key }}</div><div class="food-desc">{{ p.desc }}</div>
      <!-- ── FEAT-04 [v8.0.5]: show dual-band thresholds instead of ideal_temp/ideal_humidity ── -->
      <div class="food-meta">
        <span class="food-chip"><i class="fa-solid fa-fire" style="color:var(--amber)"></i> {{ p.heater_on }}–{{ p.heater_off }}°C</span>
        <span class="food-chip"><i class="fa-solid fa-fan" style="color:var(--teal)"></i> {{ p.fan_on }}–{{ p.fan_off }}°C</span>
      </div>
    </div>{% endfor %}
  </div>
  <div class="metric-grid">
    <div class="card-glass metric-card"><div class="metric-label">Temperature</div><div class="metric-value-wrap"><div class="metric-value hero-num" id="m-temp">{{ temperature|int if temperature else '--' }}</div><div class="metric-unit">C</div></div><svg class="sparkline" viewBox="0 0 100 30" preserveAspectRatio="none"><path id="sl-temp" d="" fill="none" stroke="var(--red)" stroke-width="1.5"/></svg></div>
    <div class="card-glass metric-card"><div class="metric-label">Humidity</div><div class="metric-value-wrap"><div class="metric-value hero-num" id="m-hum" style="color:var(--teal)">{{ humidity|int if humidity else '--' }}</div><div class="metric-unit">%</div></div><svg class="sparkline" viewBox="0 0 100 30" preserveAspectRatio="none"><path id="sl-hum" d="" fill="none" stroke="var(--teal)" stroke-width="1.5"/></svg></div>
    <div class="card-glass metric-card"><div class="metric-label">Drying Progress</div><div class="gauge-wrap"><svg viewBox="0 0 130 80"><path d="M 10 70 A 52 52 0 0 1 120 70" class="gauge-bg"/><path d="M 10 70 A 52 52 0 0 1 120 70" class="gauge-fill" id="moisture-fill" stroke="var(--green)" stroke-dasharray="163" stroke-dashoffset="163"/></svg><div class="gauge-needle" id="gauge-needle" style="transform:rotate(-90deg)"></div><div class="gauge-val hero-num" id="m-moisture">{{ "%.1f"|format(nir_moisture) if nir_moisture else '--' }}</div></div></div>
    <div class="card-glass metric-card"><div class="metric-label">Est. Remaining</div><div style="flex-grow:1;display:flex;align-items:center;justify-content:center;"><div class="metric-value-wrap"><div class="metric-value hero-num" id="m-eta" style="color:var(--amber)">{{ nir_remaining_min if nir_remaining_min else '--' }}</div><div class="metric-unit" id="m-eta-unit">{% if nir_completed %}DONE{% else %}min{% endif %}</div></div></div></div>
  </div>
  <div class="card-glass drying-panel">
    <div class="section-label"><i class="fa-solid fa-microchip"></i> DRYING SEQUENCE</div>
    <div class="drying-header">
      <div>
        <div class="drying-status-badge {% if drying_active %}dsb-active{% else %}dsb-stopped{% endif %}" id="drying-badge">{% if drying_active %}<i class="fa-solid fa-circle-notch fa-spin"></i> ACTIVE{% else %}<i class="fa-solid fa-stop-circle"></i> STOPPED{% endif %}</div>
        <div class="timer-display" id="session-timer">00:00:00</div>
      </div>
      <div class="action-btns">
        <button class="btn-ind btn-start" id="btn-start" onclick="startDrying()" {% if drying_active %}disabled{% endif %}><i class="fa-solid fa-play"></i> INITIATE</button>
        <button class="btn-ind btn-stop" id="btn-stop" onclick="stopDrying()" {% if not drying_active %}disabled{% endif %}><i class="fa-solid fa-power-off"></i> HALT</button>
        <a href="/logs/csv" class="btn-ind" style="background:rgba(255,255,255,0.03);color:var(--tp);text-decoration:none;border-color:var(--b)"><i class="fa-solid fa-download"></i> LOG</a>
      </div>
    </div>
    <div class="nir-stats-grid">
      <div class="n-stat"><span class="n-lbl">Initial M.</span><span class="n-val" id="nir-initial">{{ "%.1f"|format(nir_initial) if nir_initial else '--' }}%</span></div>
      <div class="n-stat"><span class="n-lbl">Rate/Hr</span><span class="n-val" id="nir-rate">{{ "%.2f"|format(nir_drying_rate) if nir_drying_rate else '--' }}</span></div>
      <div class="n-stat"><span class="n-lbl">Target</span><span class="n-val" id="target-m-lbl">--%</span></div>
      <div class="n-stat"><span class="n-lbl">WaterIdx</span><span class="n-val" id="nir-water-index" style="color:var(--teal)">{{ "%.4f"|format(nir_water_index) if nir_water_index else '--' }}</span></div>
      <div class="n-stat"><span class="n-lbl">NIR Sensor</span><span class="n-val" id="nir-sensor-ok" style="color:{{ 'var(--green)' if nir_ok else 'var(--red)' }}">{{ 'OK' if nir_ok else 'NO SENSOR' }}</span></div>
    </div>
    <!-- ── FEAT-05 [v8.0.5]: show dual-band thresholds in info bar ── -->
    <div style="font-size:.65rem;color:var(--tm);font-family:var(--font-mono);margin-top:12px;padding:9px 11px;background:rgba(0,0,0,0.2);border-radius:4px;border-left:2px solid var(--b-amber)">
      {% if selected_food and food_profiles[selected_food] %}{% set p=food_profiles[selected_food] %}{{ selected_food|upper }} | Heater ON&lt;{{ p.heater_on }}°C OFF≥{{ p.heater_off }}°C | Fan ON≥{{ p.fan_on }}°C OFF≤{{ p.fan_off }}°C | Zone:{{ p.zone }} | Target:{{ p.target_moisture }}%{% if drying_started %} | Started:{{ drying_started }}{% endif %}{% endif %}
    </div>
    <div class="live-summary-box" id="live-summary-box">
      <div>
        <div class="sum-item"><span class="sum-lbl">Food Profile</span><span class="sum-val" id="sum-food" style="color:#fff">--</span></div>
        <div class="sum-item"><span class="sum-lbl">Start Time</span><span class="sum-val" id="sum-start" style="color:var(--tp)">--:--</span></div>
        <div class="sum-item"><span class="sum-lbl">Temp Zone</span><span class="sum-val" id="sum-ideal-temp" style="color:var(--amber)">--</span></div>
      </div>
      <div>
        <div class="sum-item"><span class="sum-lbl">Est. Remaining</span><span class="sum-val" id="sum-eta" style="color:var(--purple)">-- min</span></div>
        <div class="sum-item"><span class="sum-lbl">Current Temp</span><span class="sum-val" id="sum-curr-temp" style="color:var(--green)">--</span></div>
        <div class="sum-item"><span class="sum-lbl">Current Moisture</span><span class="sum-val" id="sum-curr-moisture" style="color:var(--teal)">--</span></div>
      </div>
    </div>
    <div style="display:flex;justify-content:space-between;margin-top:16px;font-size:.62rem;font-family:var(--font-mono);color:var(--tm)"><span>Progress</span><span id="drying-progress">--%</span></div>
    <div class="prog-bar-container"><div class="prog-bar-fill" id="prog-bar-ui"></div></div>
  </div>
  <div class="ctrl-grid">
    <div class="card-glass">
      <div class="section-label"><i class="fa-solid fa-sliders"></i> SYSTEM CONTROL</div>
      <div class="mode-toggle">
        <button class="m-btn {% if control_mode=='AUTO' %}active{% endif %}" id="btn-auto" onclick="setMode('AUTO')">AUTO</button>
        <button class="m-btn {% if control_mode=='MANUAL' %}active{% endif %}" id="btn-manual" onclick="confirmManual()">MANUAL</button>
      </div>
      <div class="mode-desc-box mono" id="mode-desc">{% if control_mode=='AUTO' %}System maintaining profile targets automatically.{% else %}Direct hardware override. Auto-reverts after 30 min.{% endif %}</div>
      <div class="manual-grid {% if control_mode=='MANUAL' %}show{% endif %}" id="manual-panel">
        <button class="rb" onclick="ctrlRelay('heater','ON')" style="border-color:rgba(245,158,11,0.3);color:var(--amber)">HEATER ON</button>
        <button class="rb" onclick="ctrlRelay('heater','OFF')">HEATER OFF</button>
        <button class="rb" onclick="ctrlRelay('fan','ON')" style="border-color:rgba(6,182,212,0.3);color:var(--teal)">FAN ON</button>
        <button class="rb" onclick="ctrlRelay('fan','OFF')">FAN OFF</button>
      </div>
    </div>
    <div class="card-glass" style="padding:16px">
      <div class="relay-status-grid">
        <div class="relay-card heater {% if heater_status=='ON' %}on{% endif %}" id="heater-item"><i class="fa-solid fa-fire rc-icon"></i><div style="text-align:center"><div class="rc-lbl hero-num" id="heater-val">{{ heater_status }}</div><div class="rc-meta" id="heater-meta">0 Wh est.</div></div></div>
        <div class="relay-card fan {% if fan_status=='ON' %}on{% endif %}" id="fan-item"><i class="fa-solid fa-fan rc-icon"></i><div style="text-align:center"><div class="rc-lbl hero-num" id="fan-val">{{ fan_status }}</div><div class="rc-meta" id="fan-meta">0 Wh est.</div></div></div>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:.6rem;color:var(--tm);font-family:var(--font-mono);margin-top:8px"><span>Sensor: <span id="sensor-ok-lbl" style="color:{{ 'var(--green)' if sensor_ok else 'var(--red)' }}">{{ 'OK' if sensor_ok else 'FAULT' }}</span></span><span>Tick: <span id="climate-ts">{{ climate_updated or '-' }}</span></span></div>
    </div>
  </div>
  <div class="cam-ai-grid">
    <div class="card-glass" style="padding:0;overflow:hidden">
      <div class="section-label" style="margin:14px"><i class="fa-solid fa-video"></i> OPTICAL TELEMETRY</div>
      <div class="cam-wrapper" id="cam-wrap">
        {% if camera_online %}<img src="/video_feed" alt="Live" id="cam-img"><button class="fs-btn" onclick="toggleFS()"><i class="fa-solid fa-expand"></i></button><div class="cam-overlay"><div></div><span class="cam-fps">LIVE 15 FPS</span></div>
        {% else %}<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;color:var(--red)"><i class="fa-solid fa-video-slash" style="font-size:2.6rem"></i><span style="font-family:var(--font-hero);font-size:.85rem;letter-spacing:3px">SIGNAL LOST</span><button class="rb" onclick="triggerDetect()">Attempt Reinit</button></div>{% endif %}
      </div>
    </div>
    <div class="card-glass ai-panel">
      <div class="section-label" style="font-size:.68rem"><i class="fa-solid fa-brain"></i> EDGE AI ENGINE</div>
      <div class="ai-stat-row"><span>Objects</span><span class="hero-num" style="color:var(--teal)" id="obj-count">{{ count }}</span></div>
      <div class="ai-stat-row"><span>Status</span><span class="mono" id="ai-status-txt" style="color:{{ 'var(--green)' if ai_status=='ok' else 'var(--amber)' }}">{{ ai_status|upper }}</span></div>
      <div class="ai-warning orange" id="warn-no-prod"><i class="fa-solid fa-triangle-exclamation"></i> Alert: No product detected.</div>
      <div class="ai-warning" id="warn-abnorm"><i class="fa-solid fa-skull-crossbones"></i> Alert: Abnormal object detected.</div>
      <div style="font-family:var(--font-mono);font-size:.62rem;color:var(--tm);text-transform:uppercase">Detected Classes:</div>
      <div class="ai-pills" id="det-pills"></div>
      <div class="ai-result-box">{% if ai_image %}<img id="ai-result-img" src="/results/{{ ai_image }}" alt="AI">{% else %}<span id="ai-result-img" style="color:var(--tm);font-family:var(--font-mono);font-size:.72rem">Awaiting Inference...</span>{% endif %}</div>
      <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:.6rem;font-family:var(--font-mono);color:var(--tm)">Last: <span id="ai-ts">{{ ai_timestamp or '-' }}</span></span><button class="rb" style="padding:5px 10px;font-size:.65rem" onclick="triggerDetect()"><i class="fa-solid fa-crosshairs"></i> Scan</button></div>
    </div>
  </div>
  <div class="card-glass" id="session-panel" style="margin-bottom:24px">
    <div class="section-label"><i class="fa-solid fa-clock-rotate-left"></i> SESSION HISTORY</div>
    <div style="overflow-x:auto"><table class="session-table"><thead><tr><th>Food</th><th>Started</th><th>Duration</th><th>Init%</th><th>Final%</th><th>Energy</th><th>Done</th></tr></thead><tbody id="session-table-body"><tr><td colspan="7" style="text-align:center;color:var(--tm);font-size:.72rem;padding:12px;font-family:var(--font-mono)">Loading...</td></tr></tbody></table></div>
  </div>
  <div class="card-glass" id="alert-panel" style="margin-bottom:24px">
    <div class="section-label" onclick="toggleAlerts()" style="cursor:pointer;justify-content:space-between"><span><i class="fa-solid fa-terminal"></i> SYSTEM LOG</span><i class="fa-solid fa-chevron-down alert-chevron" id="alert-chevron"></i></div>
    <div id="alert-body"><div id="alert-list"><div style="text-align:center;padding:14px;font-family:var(--font-mono);font-size:.7rem;color:var(--teal)">ALL SYSTEMS NOMINAL</div></div></div>
  </div>
  <div class="section-label" style="margin-top:20px"><i class="fa-solid fa-chart-line"></i> TELEMETRY ARCHIVE</div>
  <div class="charts-grid">
    <div class="card-glass"><div class="section-label" style="font-size:.62rem;border:none;margin-bottom:4px"><i class="fa-solid fa-temperature-arrow-up"></i> TEMPERATURE</div><button class="chart-dl" onclick="downloadChart('chart-temp')"><i class="fa-solid fa-download"></i></button><div class="chart-box"><canvas id="chart-temp"></canvas></div></div>
    <div class="card-glass"><div class="section-label" style="font-size:.62rem;border:none;margin-bottom:4px"><i class="fa-solid fa-droplet"></i> HUMIDITY</div><button class="chart-dl" onclick="downloadChart('chart-humidity')"><i class="fa-solid fa-download"></i></button><div class="chart-box"><canvas id="chart-humidity"></canvas></div></div>
    <div class="card-glass"><div class="section-label" style="font-size:.62rem;border:none;margin-bottom:4px"><i class="fa-solid fa-water"></i> MOISTURE TRAJECTORY</div><button class="chart-dl" onclick="downloadChart('chart-moisture')"><i class="fa-solid fa-download"></i></button><div class="chart-box"><canvas id="chart-moisture"></canvas></div></div>
    <div class="card-glass"><div class="section-label" style="font-size:.62rem;border:none;margin-bottom:4px"><i class="fa-solid fa-bolt"></i> ENERGY PROFILE</div><div class="chart-box"><canvas id="chart-energy"></canvas></div></div>
  </div>
</div>
<div class="toast-wrap" id="toast-wrap"></div>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
<script>
"use strict";
const CSRF="{{csrf_token()}}";
const FOOD_PROFILES={{food_profiles|tojson}};
const DETECTION_INTERVAL={{DETECTION_INTERVAL}};
let currentFood="{{selected_food}}";
let dryingActive={{'true' if drying_active else 'false'}};
let currentMode="{{control_mode}}";
let dryingStartedStr="{{drying_started or ''}}";
const histTemp=Array(10).fill({{temperature or 25}});
const histHum=Array(10).fill({{humidity or 50}});
let _relayStartT={heater:0,fan:0};

// Voice alerts
const synth=window.speechSynthesis||null;
// ── FIX NEW-BUG-09 [LOW]: _voicedAbnormal declared alongside the other voice flags ──
let _voicedComplete=false,_voicedHighTemp=false,_voicedNoProduct=false,_voicedAbnormal=false;
const _speechQueue=[];
function speakOnce(t){if(!synth)return;_speechQueue.push(t);if(!synth.speaking)_drainSpeech()}
function _drainSpeech(){if(!_speechQueue.length)return;const u=new SpeechSynthesisUtterance(_speechQueue.shift());u.onend=_drainSpeech;synth.speak(u)}

function toast(msg,type='ok'){
  const w=document.getElementById('toast-wrap');const el=document.createElement('div');
  el.className=`toast-item t-${type}`;
  const ic={ok:'fa-check-circle',err:'fa-times-circle',info:'fa-info-circle'};
  el.innerHTML=`<i class="fa-solid ${ic[type]||ic.info}"></i><span>${msg}</span>`;
  el.onclick=()=>el.remove();w.appendChild(el);
  setTimeout(()=>{if(el.parentNode)el.remove();},4000);
}

// Idle session timer
let _idleTimer=null,_warnTimer=null;
function _resetIdleTimer(){
  clearTimeout(_idleTimer);clearTimeout(_warnTimer);
  _warnTimer=setTimeout(()=>toast('Session expires in 1 minute.','info'),9*60*1000);
  _idleTimer=setTimeout(()=>window.location.href='/logout',10*60*1000);
}
['mousemove','keydown','click','touchstart'].forEach(e=>document.addEventListener(e,_resetIdleTimer,{passive:true}));
_resetIdleTimer();

async function post(url,body={}){
  body._csrf_token=CSRF;
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams(body)});
  if(!r.ok){const j=await r.json().catch(()=>({}));throw new Error(j.error||`HTTP ${r.status}`);}
  return r.json();
}
function pad(n){return n<10?'0'+n:n}

setInterval(()=>{
  const now=new Date();
  document.getElementById('clock').textContent=pad(now.getDate())+'/'+pad(now.getMonth()+1)+'/'+now.getFullYear()+' '+pad(now.getHours())+':'+pad(now.getMinutes())+':'+pad(now.getSeconds());
  if(dryingActive&&dryingStartedStr){
    const s=new Date(dryingStartedStr.replace(/-/g,'/'));
    const d=Math.max(0,Math.floor((now-s)/1000));
    document.getElementById('session-timer').textContent=`${pad(Math.floor(d/3600))}:${pad(Math.floor((d%3600)/60))}:${pad(d%60)}`;
  } else document.getElementById('session-timer').textContent='00:00:00';
  // Relay usage counter
  const upRelayMeta=(id,watts)=>{
    const val=document.getElementById(id+'-val');
    if(val&&val.textContent==='ON'){
      const elap=Math.floor(Date.now()/1000)-(_relayStartT[id]||0);
      const m=document.getElementById(id+'-meta');
      if(m)m.textContent=`ON ${Math.floor(elap/60)}m ${elap%60}s | ~${Math.round(watts*(elap/3600))}Wh`;
    }
  };
  upRelayMeta('heater',500);upRelayMeta('fan',50);
},1000);

async function selectFood(food){
  if(dryingActive){toast('Halt sequence first.','err');return;}
  try{await post('/select_food',{food});currentFood=food;
    document.querySelectorAll('.food-card').forEach(c=>c.classList.remove('selected'));
    document.getElementById(`fcard-${food}`).classList.add('selected');
    updateTargetUI();updateMoistureTargetLine();toast(`Profile: ${food.toUpperCase()}`,'info');
  }catch(e){toast(e.message,'err');}
}
// ── FEAT-05 [v8.0.5]: updateTargetUI unchanged (target_moisture field retained) ──
function updateTargetUI(){const p=FOOD_PROFILES[currentFood];if(p){document.getElementById('target-m-lbl').textContent=p.target_moisture+'%';}}
updateTargetUI();

function confirmManual(){if(currentMode==='MANUAL')return;if(confirm("Enable Manual Override?\nAuto-reverts after 30 minutes."))setMode('MANUAL');}
async function setMode(mode){
  try{await post('/set_mode',{mode});currentMode=mode;
    document.getElementById('btn-auto').classList.toggle('active',mode==='AUTO');
    document.getElementById('btn-manual').classList.toggle('active',mode==='MANUAL');
    document.getElementById('manual-panel').classList.toggle('show',mode==='MANUAL');
    document.getElementById('mode-desc').textContent=mode==='AUTO'?"System maintaining profile targets automatically.":"Direct hardware override. Auto-reverts after 30 min.";
    toast(`Mode: ${mode}`,'info');
  }catch(e){toast(e.message,'err');}
}
async function ctrlRelay(device,state){
  try{
    // ── Optimistic UI update: show state change immediately ──
    const upR=(name,status)=>{const item=document.getElementById(`${name}-item`),val=document.getElementById(`${name}-val`);if(!item||!val)return;const old=val.textContent;val.textContent=status;if(status==='ON'){item.classList.add('on');if(old!=='ON')_relayStartT[name]=Math.floor(Date.now()/1000);}else{item.classList.remove('on');const m=document.getElementById(`${name}-meta`);if(m)m.textContent='0 Wh est.';}};
    upR(device,state);
    // ── Send to server and confirm ──
    await post('/control_device',{device,state});
    toast(`${device.toUpperCase()} → ${state}`,'ok');
  }catch(e){
    // ── On error, refresh state to revert UI ──
    toast(e.message,'err');
    poll();
  }
}

async function startDrying(){
  document.getElementById('btn-start').disabled=true;document.getElementById('btn-stop').disabled=false;
  try{await post('/start_drying');dryingActive=true;toast('Drying sequence initiated','ok');
    // ── FIX BUG-20 [LOW] + FIX NEW-BUG-09 [LOW]: reset ALL voice flags at session start ──
    _voicedComplete=false;_voicedHighTemp=false;_voicedNoProduct=false;_voicedAbnormal=false;
  }
  catch(e){toast(e.message,'err');document.getElementById('btn-start').disabled=false;document.getElementById('btn-stop').disabled=true;}
}
async function stopDrying(){
  document.getElementById('btn-stop').disabled=true;document.getElementById('btn-start').disabled=false;
  try{
    await post('/stop_drying');dryingActive=false;toast('Drying sequence halted','info');
    // PATCH-4: Clear speech queue on halt
    _speechQueue.length=0;if(synth&&synth.speaking)synth.cancel();
    // ── FIX BUG-20 [LOW] + FIX NEW-BUG-09 [LOW]: reset ALL voice flags at session stop ──
    _voicedComplete=false;_voicedHighTemp=false;_voicedNoProduct=false;_voicedAbnormal=false;
    refreshSessions();
  }catch(e){toast(e.message,'err');document.getElementById('btn-stop').disabled=false;document.getElementById('btn-start').disabled=true;}
}
async function triggerDetect(){try{await post('/detect_now');toast('Scan triggered','info');}catch(e){toast(e.message,'err');}}
function toggleFS(){const el=document.getElementById('cam-wrap');if(document.fullscreenElement)document.exitFullscreen();else el.requestFullscreen();}
function downloadChart(id){const a=document.createElement('a');a.href=document.getElementById(id).toDataURL('image/png');a.download=id+'.png';a.click();}

Chart.defaults.color='#7d8590';Chart.defaults.borderColor='rgba(255,255,255,0.03)';Chart.defaults.font.family="'Space Mono', monospace";
function _mkLineChart(id,color){
  const ctx=document.getElementById(id).getContext('2d');
  const grad=ctx.createLinearGradient(0,0,0,190);grad.addColorStop(0,color+'30');grad.addColorStop(1,'transparent');
  return new Chart(ctx,{type:'line',data:{labels:[],datasets:[{data:[],borderColor:color,backgroundColor:grad,fill:true,tension:0.35,pointRadius:0,borderWidth:1.5}]},
    options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},
      scales:{x:{display:false},y:{grid:{color:'rgba(255,255,255,0.03)'},ticks:{font:{size:10}}}}}});
}
const tempChart=_mkLineChart('chart-temp','#ef4444');
const humidityChart=_mkLineChart('chart-humidity','#06b6d4');
const moistureChart=_mkLineChart('chart-moisture','#22c55e');
const energyChart=new Chart(document.getElementById('chart-energy').getContext('2d'),{type:'doughnut',
  data:{labels:['Heater','Fan'],datasets:[{data:[0.001,0.001],backgroundColor:['#f59e0b','#06b6d4'],borderWidth:0}]},
  options:{responsive:true,maintainAspectRatio:false,cutout:'72%',plugins:{legend:{position:'right',labels:{color:'#e6edf3'}}}}});

// PATCH-6: Target line always same length as moisture data
function updateMoistureTargetLine(){
  const p=FOOD_PROFILES[currentFood];if(!p||!moistureChart)return;
  if(moistureChart.data.datasets.length<2){
    moistureChart.data.datasets.push({label:'Target',data:[],borderColor:'#f59e0b',borderDash:[5,5],borderWidth:1.5,pointRadius:0,fill:false,tension:0});
  }
  moistureChart.data.datasets[1].data=Array(moistureChart.data.datasets[0].data.length).fill(p.target_moisture);
}

async function refreshChartData(){
  try{
    const r=await fetch('/chart_data');if(!r.ok)return;const d=await r.json();
    tempChart.data.labels=d.labels;tempChart.data.datasets[0].data=d.temp;tempChart.update('none');
    humidityChart.data.labels=d.labels;humidityChart.data.datasets[0].data=d.humidity;humidityChart.update('none');
    moistureChart.data.labels=d.labels;moistureChart.data.datasets[0].data=d.moisture;
    updateMoistureTargetLine();  // PATCH-6: rebuild target line after data update
    moistureChart.update('none');
  }catch(e){}
}
function drawSparkline(id,arr,mn,mx){const p=document.getElementById(id);if(!p)return;const w=100,h=30,range=mx-mn||1;const pts=arr.map((v,i)=>`${(i/(arr.length-1))*w},${h-((v-mn)/range)*h}`);p.setAttribute('d',`M ${pts.join(' L ')}`);}
function updateGauge(pct){
  const arcLen=163;const fill=document.getElementById('moisture-fill');const needle=document.getElementById('gauge-needle');
  if(fill){fill.style.strokeDashoffset=arcLen-(arcLen*(pct/100));fill.setAttribute('stroke',pct<40?'var(--green)':(pct<70?'var(--amber)':'var(--red)'));}
  if(needle)needle.style.transform=`rotate(${-90+(pct/100)*180}deg)`;
}
// ── FEAT-05 [v8.0.5]: colour based on dual-band thresholds ──
function updateTempColor(temp){
  const el=document.getElementById('m-temp');if(!el)return;
  const p=FOOD_PROFILES[currentFood];if(!p||temp==null)return;
  // blue = below heater_on (too cold), green = in zone, red = above fan_on (too hot)
  el.style.color=temp<p.heater_on?'#60a5fa':(temp>=p.fan_on?'var(--red)':'var(--green)');
}

// PATCH-5: Summary box correctly resets when drying stops
function updateSummaryBox(d){
  const box=document.getElementById('live-summary-box');
  const set=(id,v)=>{const e=document.getElementById(id);if(e)e.textContent=v;};
  const p=FOOD_PROFILES[d.selected_food];
  if(!d.drying_active){
    box.style.opacity='0.35';
    set('sum-food',d.selected_food?d.selected_food.toUpperCase():'--');
    set('sum-start','--:--');
    set('sum-eta','-- min');
    // ── FEAT-05 [v8.0.5]: show operating zone instead of ideal_temp ──
    set('sum-ideal-temp',p?p.zone:'--');
    set('sum-curr-temp','--');
    set('sum-curr-moisture','--');
    return;
  }
  box.style.opacity='1';
  set('sum-food',(d.selected_food||'--').toUpperCase());
  let startStr='--:--';
  if(d.drying_started){const tp=d.drying_started.split(' ')[1];if(tp){const hm=tp.split(':');startStr=hm[0]+':'+hm[1];}}
  set('sum-start',startStr);
  set('sum-eta',d.nir_completed?'DONE':(d.nir_remaining_min!=null?d.nir_remaining_min+' MIN':'-- min'));
  set('sum-curr-moisture',d.nir_moisture!=null?d.nir_moisture.toFixed(1)+'%':'--');
  if(p){
    // ── FEAT-05 [v8.0.5]: show operating zone instead of ideal_temp ──
    set('sum-ideal-temp',p.zone);
    if(d.temperature!=null){
      const tv=Math.round(d.temperature);set('sum-curr-temp',tv+'C');
      const te=document.getElementById('sum-curr-temp');if(te){
        // blue=cold, green=in zone, red=hot
        te.style.color=tv<p.heater_on?'#60a5fa':(tv>=p.fan_on?'var(--red)':'var(--green)');
      }
    } else set('sum-curr-temp','--');
  } else {set('sum-ideal-temp','--');set('sum-curr-temp','--');}
}

function checkVoiceAlerts(d){
  const p=FOOD_PROFILES[d.selected_food];if(!p)return;
  if(d.nir_completed&&!_voicedComplete){_voicedComplete=true;speakOnce("Drying process complete.");}
  // ── FEAT-05 [v8.0.5]: warn when temp reaches fan_on threshold (overheating) ──
  if(d.temperature&&d.temperature>=p.fan_on){if(!_voicedHighTemp){_voicedHighTemp=true;speakOnce("Temperature warning. Fan activated.");}}else _voicedHighTemp=false;
  if(d.yolo_no_product&&!_voicedNoProduct){_voicedNoProduct=true;speakOnce("No product detected.");}else if(!d.yolo_no_product)_voicedNoProduct=false;
  if(!d.drying_active)_voicedComplete=false;
}

function applyState(d){
  const safeHTML=str=>String(str).replace(/[&<>'"]/g,t=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":"&#39;",'"':'&quot;'}[t]||t));
  const set=(id,v)=>{const e=document.getElementById(id);if(e&&v!=null)e.textContent=v;};
  document.getElementById('conn-ind').className="conn-indicator";
  set('m-temp',d.temperature!=null?Math.round(d.temperature):'--');
  set('m-hum',d.humidity!=null?Math.round(d.humidity):'--');
  set('m-moisture',d.nir_moisture!=null?d.nir_moisture.toFixed(1):'--');
  updateTempColor(d.temperature);
  if(d.temperature!=null){histTemp.shift();histTemp.push(d.temperature);drawSparkline('sl-temp',histTemp,Math.min(...histTemp)-2,Math.max(...histTemp)+2);}
  if(d.humidity!=null){histHum.shift();histHum.push(d.humidity);drawSparkline('sl-hum',histHum,0,100);}
  if(d.nir_moisture!=null){let pct=0;if(d.nir_completed){pct=100;}else if(d.nir_initial&&d.nir_moisture&&d.selected_food){const tgt=FOOD_PROFILES[d.selected_food].target_moisture;const range=d.nir_initial-tgt;pct=range>0?Math.min(100,Math.max(0,((d.nir_initial-d.nir_moisture)/range)*100)):0;}updateGauge(pct);}
  const etaEl=document.getElementById('m-eta');
  if(d.nir_completed){set('m-eta','Done');set('m-eta-unit','DONE');if(etaEl)etaEl.style.color='var(--green)';}
  else{set('m-eta',d.nir_remaining_min!=null?d.nir_remaining_min:'--');set('m-eta-unit','min');if(etaEl)etaEl.style.color='var(--amber)';}
  set('nir-initial',d.nir_initial!=null?d.nir_initial.toFixed(1)+'%':'--');
  set('nir-rate',d.nir_drying_rate!=null?d.nir_drying_rate.toFixed(2):'--');
  set('nir-water-index',d.nir_water_index!=null?d.nir_water_index.toFixed(4):'--');
  let progPct=0;
  if(d.nir_completed)progPct=100;
  else if(d.nir_initial&&d.nir_moisture&&d.selected_food){const tgt=FOOD_PROFILES[d.selected_food].target_moisture;const range=d.nir_initial-tgt;progPct=range>0?Math.min(100,Math.max(0,((d.nir_initial-d.nir_moisture)/range)*100)):0;}
  const progUi=document.getElementById('prog-bar-ui');if(progUi)progUi.style.width=progPct+'%';
  const progLbl=document.getElementById('drying-progress');if(progLbl)progLbl.textContent=progPct.toFixed(0)+'%';
  set('climate-ts',d.climate_updated||'-');
  const sb=document.getElementById('sys-badge');if(sb){sb.className=`status-badge sb-${d.system_status}`;set('sys-badge-txt',(d.system_status||'').toUpperCase());}
  const setHpDot=(id,ok,faultClass)=>{const el=document.getElementById(id);if(!el)return;el.classList.toggle(faultClass||'fault',!ok);el.querySelector('.hp-dot').style.background=ok?'var(--green)':'var(--red)';};
  setHpDot('hp-sen',d.sensor_ok);setHpDot('hp-cam',d.camera_online);
  const hpAi=document.getElementById('hp-ai');if(hpAi)hpAi.querySelector('.hp-dot').style.background=d.ai_status==='ok'?'var(--green)':'var(--amber)';
  // ── FIX-NIR-SIM-03 [MEDIUM]: keep NIR pill red with 'NO SENSOR' text on every poll ──
  const hpNir=document.getElementById('hp-nir');
  if(hpNir){
    hpNir.querySelector('.hp-dot').style.background=d.nir_ok?'var(--green)':'var(--red)';
    hpNir.classList.toggle('fault',!d.nir_ok);
    const nirLbl=document.getElementById('sys-nir-lbl');
    if(nirLbl){
      nirLbl.textContent=d.nir_ok?'OK':'NO SENSOR';
      nirLbl.style.color=d.nir_ok?'inherit':'var(--red)';
    }
  }
  // ── FIX-AUDIT-02 [MEDIUM]: nir-sensor-ok in the info bar was never updated by JS;
  //    it was stuck on the initial Jinja render. Now synced on every poll. ──
  const nirInfoLbl=document.getElementById('nir-sensor-ok');
  if(nirInfoLbl){nirInfoLbl.textContent=d.nir_ok?'OK':'NO SENSOR';nirInfoLbl.style.color=d.nir_ok?'var(--green)':'var(--red)';}
  const sOkLbl=document.getElementById('sensor-ok-lbl');if(sOkLbl){sOkLbl.textContent=d.sensor_ok?'OK':'FAULT';sOkLbl.style.color=d.sensor_ok?'var(--green)':'var(--red)';}
  set('obj-count',d.count??0);set('ai-ts',d.ai_timestamp||'-');
  const asT=document.getElementById('ai-status-txt');if(asT){asT.textContent=(d.ai_status||'').toUpperCase();asT.style.color=d.ai_status==='ok'?'var(--green)':'var(--amber)';}
  const pillsEl=document.getElementById('det-pills');
  if(pillsEl){pillsEl.innerHTML=(d.detected_classes&&d.detected_classes.length)?d.detected_classes.map(c=>`<span class="det-pill">${safeHTML(c)}</span>`).join(''):'<span style="color:var(--tm);font-size:.72rem;font-family:var(--font-mono)">No detections</span>';}
  document.getElementById('warn-no-prod').classList.toggle('show',!!d.yolo_no_product);
  document.getElementById('warn-abnorm').classList.toggle('show',!!d.yolo_abnormal);
  if(d.ai_image){let img=document.getElementById('ai-result-img');if(img&&img.tagName==='IMG')img.src=`/results/${d.ai_image}?t=${Date.now()}`;else if(img)img.outerHTML=`<img id="ai-result-img" src="/results/${d.ai_image}?t=${Date.now()}" alt="AI">`;}
  if(d.camera_online){const cw=document.getElementById('cam-wrap');if(cw&&!document.getElementById('cam-img'))cw.innerHTML='<img src="/video_feed" alt="Live" id="cam-img"><button class="fs-btn" onclick="toggleFS()"><i class="fa-solid fa-expand"></i></button><div class="cam-overlay"><div></div><span class="cam-fps">LIVE 15 FPS</span></div>';}
  // Relay state
  const upR=(name,status)=>{const item=document.getElementById(`${name}-item`),val=document.getElementById(`${name}-val`);if(!item||!val)return;const old=val.textContent;val.textContent=status;if(status==='ON'){item.classList.add('on');if(old!=='ON')_relayStartT[name]=Math.floor(Date.now()/1000);}else{item.classList.remove('on');const m=document.getElementById(`${name}-meta`);if(m)m.textContent='0 Wh est.';}};
  upR('heater',d.heater_status);upR('fan',d.fan_status);
  const db=document.getElementById('drying-badge');if(db){db.innerHTML=d.drying_active?'<i class="fa-solid fa-circle-notch fa-spin"></i> ACTIVE':'<i class="fa-solid fa-stop-circle"></i> STOPPED';db.className=`drying-status-badge ${d.drying_active?'dsb-active':'dsb-stopped'}`;}
  document.getElementById('btn-start').disabled=!!d.drying_active;document.getElementById('btn-stop').disabled=!d.drying_active;
  dryingActive=!!d.drying_active;dryingStartedStr=d.drying_started||'';
  if(d.control_mode&&d.control_mode!==currentMode){currentMode=d.control_mode;document.getElementById('btn-auto').classList.toggle('active',currentMode==='AUTO');document.getElementById('btn-manual').classList.toggle('active',currentMode==='MANUAL');document.getElementById('manual-panel').classList.toggle('show',currentMode==='MANUAL');}
  if(d.selected_food&&d.selected_food!==currentFood){currentFood=d.selected_food;document.querySelectorAll('.food-card').forEach(c=>c.classList.remove('selected'));const fc=document.getElementById(`fcard-${currentFood}`);if(fc)fc.classList.add('selected');updateTargetUI();updateMoistureTargetLine();}
  document.querySelectorAll('.food-card').forEach(c=>c.classList.toggle('locked',dryingActive));
  if(d.heater_on_secs>0||d.fan_on_secs>0){const hw=(d.heater_on_secs/3600)*500,fw=(d.fan_on_secs/3600)*50;energyChart.data.datasets[0].data=[hw||0.001,fw||0.001];energyChart.update('none');}
  checkVoiceAlerts(d);updateSummaryBox(d);
}

let alertsExpanded=true;
function toggleAlerts(){alertsExpanded=!alertsExpanded;document.getElementById('alert-body').style.display=alertsExpanded?'block':'none';document.getElementById('alert-chevron').classList.toggle('collapsed',!alertsExpanded);}
async function refreshAlerts(){
  try{const r=await fetch('/alerts');if(!r.ok)return;const data=await r.json();const list=document.getElementById('alert-list');if(!list)return;
  if(!data.length){list.innerHTML='<div style="text-align:center;padding:14px;font-family:var(--font-mono);font-size:.7rem;color:var(--teal)">ALL SYSTEMS NOMINAL</div>';return;}
  const colors={CRITICAL:'var(--red)',WARNING:'var(--amber)',INFO:'var(--teal)',ERROR:'var(--red)',HIGH:'var(--amber)'};
  list.innerHTML=data.slice(0,10).map(a=>{const c=colors[a.level]||'var(--amber)';return`<div style="display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:.5px solid var(--b)"><span style="font-size:.58rem;font-family:var(--font-mono);background:${c}22;color:${c};border:.5px solid ${c}44;padding:2px 6px;border-radius:4px;white-space:nowrap">${a.level}</span><div><div style="font-size:.58rem;color:var(--tm);font-family:var(--font-mono)">${a.ts}</div><div style="font-size:.72rem;margin-top:2px">${a.message}</div></div></div>`;}).join('');
  }catch(e){}
}
async function refreshSessions(){
  try{const r=await fetch('/sessions');if(!r.ok)return;const sessions=await r.json();const el=document.getElementById('session-table-body');if(!el)return;
  if(!sessions.length){el.innerHTML='<tr><td colspan="7" style="text-align:center;color:var(--tm);font-size:.7rem;padding:12px;font-family:var(--font-mono)">No sessions yet</td></tr>';return;}
  el.innerHTML=sessions.slice(0,5).map(s=>`<tr style="border-bottom:.5px solid var(--b);font-size:.7rem;font-family:var(--font-mono)"><td style="padding:7px 5px;color:var(--tp)">${s.food?s.food.toUpperCase():'--'}</td><td style="padding:7px 5px;color:var(--tm)">${s.started?s.started.slice(11,16):'--'}</td><td style="padding:7px 5px">${s.elapsed_min||'--'} min</td><td style="padding:7px 5px;color:var(--teal)">${s.initial_moisture!=null?s.initial_moisture+'%':'--'}</td><td style="padding:7px 5px;color:var(--green)">${s.final_moisture!=null?s.final_moisture+'%':'--'}</td><td style="padding:7px 5px;color:var(--amber)">${((s.heater_wh||0)+(s.fan_wh||0)).toFixed(1)} Wh</td><td style="padding:7px 5px">${s.completed?'<span style=\'color:var(--green)\'>Done</span>':'<span style=\'color:var(--amber)\'>--</span>'}</td></tr>`).join('');
  }catch(e){}
}
refreshAlerts();setInterval(refreshAlerts,30000);
refreshSessions();

let fails=0;
async function poll(){
  try{const r=await fetch('/latest');if(r.ok){fails=0;applyState(await r.json());}else throw new Error("Bad response");}
  catch(e){fails++;if(fails>=3)document.getElementById('conn-ind').className="conn-indicator conn-error";}
}
poll();setInterval(poll,3000);refreshChartData();setInterval(refreshChartData,10000);updateMoistureTargetLine();
// ── FIX-CACHE-02 [HIGH]: Desktop browsers throttle setInterval to ~1/min in
//    background tabs. When user returns, data is stale. This fires an immediate
//    poll + chart refresh + alerts + sessions reload on tab re-focus. ──
document.addEventListener('visibilitychange',()=>{if(!document.hidden){poll();refreshChartData();refreshAlerts();refreshSessions();}});
</script>
</body>
</html>"""

# ─────────────────────────────────────────────────────────────────────────────
# PWA (Progressive Web App)  — drop solar_pwa.py next to this file
# ─────────────────────────────────────────────────────────────────────────────
try:
    from solar_pwa import register_pwa
    register_pwa(app, login_required, AUTH_USERNAME, AUTH_PASSWORD_HASH, VIEWER_PASSWORD)
    log.info("PWA routes registered → /app  /manifest.json  /sw.js")
except ImportError:
    log.info("solar_pwa.py not found — PWA disabled (optional)")
except Exception as _pwa_err:
    log.warning(f"PWA init failed: {_pwa_err} — continuing without PWA")

# ─────────────────────────────────────────────────────────────────────────────
# SIGNAL HANDLERS  [FIX BUG-03: SIGTERM/SIGHUP cut relays before process exits]
# ─────────────────────────────────────────────────────────────────────────────
def _signal_handler(signum, frame):
    """Called by systemd/Docker SIGTERM or 'kill <pid>'. Kill relays FIRST."""
    global _shutdown_done
    log.warning(f"Signal {signum} received — initiating emergency relay shutoff and shutdown.")
    _relays_off_immediate()   # ── FIX BUG-03 [CRITICAL]: relays OFF before any cleanup ──
    # ── FIX NEW-BUG-01 [CRITICAL]: guard prevents a second shutdown() call; os._exit(0)
    #    bypasses the finally: block entirely, eliminating the double-shutdown sequence
    #    that previously caused GPIO.cleanup() and dht.exit() to be called twice. ──
    if not _shutdown_done:
        _shutdown_done = True
        shutdown()
    os._exit(0)               # ── FIX NEW-BUG-01 [CRITICAL]: bypass finally; no double-call ──

# Register before app.run() so they are active during Flask startup
signal.signal(signal.SIGTERM, _signal_handler)  # systemd/Docker stop
signal.signal(signal.SIGHUP,  _signal_handler)  # terminal hangup / nohup restart

# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    startup()

    # ── Ngrok Tunnel ──────────────────────────────────────────────────────────
    try:
        import os as _os_ngrok
        _ngrok_token = _os_ngrok.environ.get("NGROK_AUTHTOKEN")
        if _ngrok_token:
            from pyngrok import ngrok as ngrok_client
            ngrok_client.set_auth_token(_ngrok_token)
            _ngrok_domain = _os_ngrok.environ.get("NGROK_DOMAIN")
            if _ngrok_domain:
                _tunnel = ngrok_client.connect(SERVER_PORT, domain=_ngrok_domain)
            else:
                _tunnel = ngrok_client.connect(SERVER_PORT)
            log.info(f"Ngrok tunnel active: {_tunnel.public_url}")
        else:
            log.warning("No NGROK_AUTHTOKEN found — skipping tunnel.")
    except Exception as _ng_err:
        log.warning(f"Ngrok failed: {_ng_err} — continuing without tunnel.")

    try:
        # ── FIX BUG-10 [MEDIUM]: use Waitress production WSGI when available ──
        if _WAITRESS_AVAILABLE:
            # ── FIX NEW-BUG-06 [MEDIUM]: threads raised from 8 to 16 so MJPEG video
            #    connections (up to MAX_VIDEO_CLIENTS=3) cannot exhaust the thread pool
            #    and block safety-critical routes like /stop_drying ──
            log.info(f"Starting Waitress (production WSGI) on 0.0.0.0:{SERVER_PORT}")
            _waitress_serve(app, host="0.0.0.0", port=SERVER_PORT,
                            threads=16, channel_timeout=30)  # ── FIX NEW-BUG-06: was threads=8 ──
        else:
            log.warning("Waitress unavailable — using Flask dev server (not for production).")
            log.info(f"Starting Flask threaded on 0.0.0.0:{SERVER_PORT}")
            app.run(host="0.0.0.0",port=SERVER_PORT,debug=False,use_reloader=False,threaded=True)
    except KeyboardInterrupt:
        log.info("KeyboardInterrupt - shutting down.")
    finally:
        # ── FIX NEW-BUG-01 [CRITICAL]: guard prevents double shutdown() when SIGTERM
        #    was already handled (os._exit avoids this path, but KeyboardInterrupt does not) ──
        if not _shutdown_done:
            shutdown()
