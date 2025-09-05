# ---------- SINAD ----------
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

# Parámetros del scope
fs = 10_000
f0 = 1000

# FFT
fft = np.fft.fft(data)
freqs = np.fft.fftfreq(len(data), 1/fs)
mag = np.abs(fft)[:len(fft)//2]

# Potencias
fund_bin = np.argmin(np.abs(freqs - f0))
signal_power = mag[fund_bin]**2
total_power = np.sum(mag**2)
noise_dist_power = total_power - signal_power

SINAD = 10 * np.log10(signal_power / noise_dist_power)
print(f"SINAD = {SINAD:.2f} dB")

gen.write("OUTP OFF")
