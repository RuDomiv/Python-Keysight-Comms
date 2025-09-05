# ---------------- CONFIGURACIÓN ---------------- 
resource_name = 'USB0::0x0957::0x1796::MY62160727::0::INSTR'
time_scale = 0.2      # 200 ms/div
sample_points = 1000
channel = "CHAN1"
volt_scale = 0.2      # 200 mV/div

# ---------------- CÓDIGO ---------------- 
import pyvisa
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import time

class Oscilloscope:
    def __init__(self, resource):
        self.resource = resource
        self.rm = pyvisa.ResourceManager()
        self.inst = None

    def connect(self):
        self.inst = self.rm.open_resource(self.resource)
        self.inst.timeout = 10000
        self.inst.write_termination = "\n"
        self.inst.read_termination = "\n"
        idn = self.inst.query("*IDN?")
        print("Conectado a:", idn.strip())

    def configure(self):
        self.inst.write("*RST")
        self.inst.write("*CLS")
        
        # Escala de tiempo 200 ms/div
        self.inst.write(f":TIM:SCAL {time_scale}")
        
        # Canal 1: 200 mV/div
        self.inst.write(f":CHAN1:SCAL {volt_scale}")
        
        # Acoplamiento AC en canal 1
        self.inst.write(":CHAN1:COUP AC")
        
        # Trigger en canal 1 al 50%, en modo NORMAL
        self.inst.write(":TRIG:SOUR CHAN1")
        self.inst.write(":TRIG:LEV 50 PERC")
        self.inst.write(":TRIG:MODE NORM")
        
        # BW Limit en canal 1 (20 MHz típico)
        self.inst.write(":CHAN1:BW 20")
        
        # Configuración adquisición
        self.inst.write(":ACQ:TYPE NORM")
        self.inst.write(f":WAV:SOUR {channel}")
        self.inst.write(":WAV:FORM BYTE")
        self.inst.write(":WAV:POIN:MODE RAW")
        self.inst.write(f":WAV:POIN {sample_points}")

    def acquire_waveform(self):
        pre = self.inst.query(":WAV:PRE?").split(',')
        xincr = float(pre[4]); xzero = float(pre[5])
        yinc = float(pre[7]); yzero = float(pre[8]); yref = float(pre[9])

        self.inst.write(":WAV:DATA?")
        raw = self.inst.read_raw()
        n = int(raw[1:2]); header_len = 2 + n
        data_len = int(raw[2:2+n])
        data = raw[header_len:header_len+data_len]

        ydata = np.frombuffer(data, dtype=np.uint8)
        y = (ydata - yref) * yinc + yzero
        x = xzero + np.arange(len(y)) * xincr
        return x, y

    def close(self):
        self.inst.close()
        self.rm.close()


if __name__ == "__main__":
    scope = Oscilloscope(resource_name)
    scope.connect()
    scope.configure()

    # Configurar la gráfica
    plt.style.use("seaborn-v0_8")
    fig, ax = plt.subplots()
    line, = ax.plot([], [])
    ax.set_title("Forma de onda en tiempo real - Osciloscopio")
    ax.set_xlabel("Tiempo (s)")
    ax.set_ylabel("Voltaje (V)")
    ax.grid(True)

    def update(frame):
        t, y = scope.acquire_waveform()
        print("Muestras en vivo:")
        for i in range(min(5, len(t))):
            print(f"t={t[i]:.6e} s, V={y[i]:.3f}")
        print("----")
        line.set_data(t, y)
        ax.relim()
        ax.autoscale_view()
        return line,

    # 🚀 Ajusta el intervalo aquí (en ms). 
    # Ponlo entre 500 y 1000 ms para señales lentas
    ani = FuncAnimation(fig, update, interval=800, blit=False)


    ani = FuncAnimation(fig, update, interval=1, blit=False)

    try:
        plt.show()
    finally:
        scope.close()
