import serial

def read_adc_value(ser):
    # Buscar cabecera
    while True:
        b1 = ser.read(1)
        if not b1:
            return None
        b1 = b1[0]
        if (b1 & 0x80) == 0x80:
            break
    b2 = ser.read(1)
    b3 = ser.read(1)
    if len(b2) < 1 or len(b3) < 1:
        return None
    b2 = b2[0]
    b3 = b3[0]
    if b3 != 0xFF:
        return None
    adc_val = ((b1 & 0x7F) << 5) | ((b2 >> 3) & 0x1F)
    return adc_val


if __name__ == "__main__":
    ser = serial.Serial("COM5", 57600, timeout = 1)  # Cambia a tu puerto
    while True:
        val = read_adc_value(ser)
        if val is not None:
            print("ADC =", val)

