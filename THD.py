# ---------- THD ----------
import pyvisa
import numpy as np

# Configuración VISA
rm = pyvisa.ResourceManager()
gen = rm.open_resource('USB0::GEN::INSTR')
osc = rm.open_resource('USB0::OSC::INSTR')

# Configurar generador
gen.write("FUNC SIN")
gen.write("FREQ 1E3")
gen.write("VOLT 1")
gen.write("OUTP ON")

# Capturar datos desde osciloscopio
osc.write("DATA:SOURCE CH1")
osc.write("DATA:ENC RPB")
data = osc.query_binary_values("CURVE?", datatype='b', container=np.array)

# Parámetros del scope (ejemplo: 10 kSa/s)
fs = 10_000
f0 = 1000

# FFT
fft = np.fft.fft(data)
freqs = np.fft.fftfreq(len(data), 1/fs)
mag = np.abs(fft)[:len(fft)//2]

# Fundamental
fund_bin = np.argmin(np.abs(freqs - f0))
V1 = mag[fund_bin]

# Armónicas
Vharm = []
for n in range(2,6):
    idx = np.argmin(np.abs(freqs - n*f0))
    Vharm.append(mag[idx])

THD = np.sqrt(np.sum(np.array(Vharm)**2)) / V1
print(f"THD = {THD*100:.2f}%")

gen.write("OUTP OFF")
