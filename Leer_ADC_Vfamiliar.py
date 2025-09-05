# archivo: serial_plot_bin.py
# Requisitos: pip install pyserial matplotlib numpy

import sys
import struct
from collections import deque

import numpy as np
import serial
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# ---------------- CONFIGURACION ----------------
PORT         = "COM4"           # Windows: "COM3", Linux: "/dev/ttyUSB0" o "/dev/ttyACM0", macOS: "/dev/tty.usbserial-xxx"
BAUD         = 19200
CHANNELS     = 1                # 1 o 2 (o más si tu frame lo permite)
ENDIANNESS   = "<"              # "<" little-endian, ">" big-endian
TYPE_CODE    = "H"              # "H" = uint16, "h" = int16, "I" = uint32, etc.
SAMPLES_PER_READ = 128          # cuánto intentar leer por tirada (por canal)
WINDOW_SIZE  = 2000             # muestras visibles por canal en la gráfica
Y_SCALE      = (0, 4095)        # límites Y (ajusta a tu ADC)
LINE_WIDTH   = 1.2
# Si tu emisor manda un encabezado por frame (p. ej. 0xA5 0x5A), define aquí:
USE_HEADER = False
HEADER_BYTES = b"\xA5\x5A"  # o el que realmente envíes
# ------------------------------------------------

BYTES_PER_FRAME = struct.calcsize(TYPE_CODE) * CHANNELS
FRAME_STRUCT = struct.Struct(ENDIANNESS + TYPE_CODE * CHANNELS)
DTYPE = np.dtype(ENDIANNESS + TYPE_CODE)

def open_serial():
    return serial.Serial(PORT, BAUD, timeout=0.05)

def resync_to_header(buf: bytearray) -> None:
    """Si se usa encabezado, descarta hasta encontrarlo alineado."""
    if not USE_HEADER or len(buf) < len(HEADER_BYTES):
        return
    idx = buf.find(HEADER_BYTES)
    if idx == -1:
        # Conservar últimos len(header)-1 bytes para capturar headers partidos
        k = len(HEADER_BYTES)
        if len(buf) > k - 1:
            del buf[:-(k - 1)]
    else:
        del buf[:idx]

def parse_frames(buf: bytearray):
    """Extrae tantas tramas completas como haya del buffer.
    Devuelve np.array shape (n, CHANNELS) con dtype correcto."""
    if USE_HEADER:
        frame_size = len(HEADER_BYTES) + BYTES_PER_FRAME
        n_frames = len(buf) // frame_size
        if n_frames == 0:
            return None
        out = []
        start = 0
        for _ in range(n_frames):
            if buf[start:start+len(HEADER_BYTES)] != HEADER_BYTES:
                resync_to_header(buf)
                return None
            payload_start = start + len(HEADER_BYTES)
            payload = buf[payload_start:payload_start+BYTES_PER_FRAME]
            if len(payload) != BYTES_PER_FRAME:
                break
            out.append(FRAME_STRUCT.unpack(payload))
            start += frame_size
        if start > 0:
            del buf[:start]
        if out:
            return np.array(out, dtype=DTYPE)
        return None
    else:
        n_frames = len(buf) // BYTES_PER_FRAME
        if n_frames == 0:
            return None
        end = n_frames * BYTES_PER_FRAME
        payload_view = memoryview(buf)[:end]
        data = np.frombuffer(payload_view, dtype=DTYPE).copy()  # copy() para evitar BufferError
        del payload_view
        del buf[:end]
        return data.reshape(-1, CHANNELS)

def main():
    try:
        ser = open_serial()
        print(f"Conectado a {PORT} @ {BAUD} bps")
    except Exception as e:
        print(f"No se pudo abrir {PORT}: {e}")
        sys.exit(1)

    # Buffers por canal para ventana deslizante
    traces = [deque(maxlen=WINDOW_SIZE) for _ in range(CHANNELS)]
    for ch in range(CHANNELS):
        traces[ch].extend([0] * WINDOW_SIZE)

    # Gráfica
    plt.figure(figsize=(10, 5))
    ax = plt.gca()
    lines = []
    x = np.arange(WINDOW_SIZE)
    for ch in range(CHANNELS):
        (ln,) = ax.plot(x, np.zeros_like(x), linewidth=LINE_WIDTH, label=f"Canal {ch+1}")
        lines.append(ln)

    ax.set_ylim(*Y_SCALE)
    ax.set_xlim(0, WINDOW_SIZE - 1)
    ax.set_xlabel("Muestra (ventana deslizante)")
    ax.set_ylabel("Valor")
    ax.set_title("Lectura serial binaria en tiempo real")
    ax.grid(True, linestyle="--", alpha=0.4)
    if CHANNELS > 1:
        ax.legend(loc="upper right")

    rx_buf = bytearray()

    def update(_frame):
        nonlocal ser
        to_read = max(BYTES_PER_FRAME * SAMPLES_PER_READ, 64)
        try:
            chunk = ser.read(to_read)
        except Exception:
            try:
                ser.close()
            except Exception:
                pass
            try:
                ser = open_serial()
                print("Puerto reconectado.")
                chunk = ser.read(to_read)
            except Exception:
                chunk = b""

        if chunk:
            rx_buf.extend(chunk)
            if USE_HEADER:
                resync_to_header(rx_buf)

        data = parse_frames(rx_buf)
        if data is not None and len(data) > 0:
            for ch in range(CHANNELS):
                traces[ch].extend(data[:, ch])

        for ch in range(CHANNELS):
            y = np.fromiter(traces[ch], dtype=float, count=WINDOW_SIZE)
            lines[ch].set_ydata(y)

        return lines

    ani = FuncAnimation(plt.gcf(), update, interval=20, blit=False)
    try:
        plt.tight_layout()
        plt.show()
    finally:
        try:
            ser.close()
        except Exception:
            pass

if __name__ == "__main__":
    main()
