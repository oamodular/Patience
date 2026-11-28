import math
import time
import board
import busio
import digitalio
import analogio
import adafruit_ad569x
import pwmio

i2c = busio.I2C(board.GP1, board.GP0, frequency=400_000)
dac = adafruit_ad569x.Adafruit_AD569x(i2c)
dac.gain = True

potentiometer = analogio.AnalogIn(board.GP28)

lock_switch = digitalio.DigitalInOut(board.GP4)
lock_switch.switch_to_input(pull=digitalio.Pull.DOWN)

reset_button = digitalio.DigitalInOut(board.GP21)
reset_button.switch_to_input(pull=digitalio.Pull.DOWN)

range_switch = digitalio.DigitalInOut(board.GP22)
range_switch.switch_to_input(pull=digitalio.Pull.DOWN)

wave_paddle = digitalio.DigitalInOut(board.GP2)
wave_paddle.switch_to_input(pull=digitalio.Pull.DOWN)

pwm_freq = 5000
voltage_leds = [
    pwmio.PWMOut(board.GP20, frequency=pwm_freq, duty_cycle=0),
    pwmio.PWMOut(board.GP19, frequency=pwm_freq, duty_cycle=0)
]

timescale_leds = [
    digitalio.DigitalInOut(board.GP12),
    digitalio.DigitalInOut(board.GP13),
    digitalio.DigitalInOut(board.GP14),
    digitalio.DigitalInOut(board.GP15),
    digitalio.DigitalInOut(board.GP16),
    digitalio.DigitalInOut(board.GP17),
    digitalio.DigitalInOut(board.GP18)
]
for led in timescale_leds:
    led.direction = digitalio.Direction.OUTPUT
    led.value = False

wave_leds = [
    digitalio.DigitalInOut(board.GP5),
    digitalio.DigitalInOut(board.GP6),
    digitalio.DigitalInOut(board.GP7),
    digitalio.DigitalInOut(board.GP8),
    digitalio.DigitalInOut(board.GP9),
    digitalio.DigitalInOut(board.GP10),
    digitalio.DigitalInOut(board.GP11)
]
for led in wave_leds:
    led.direction = digitalio.Direction.OUTPUT
    led.value = False

t_years = 1
t_months = t_years * 12
t_days = t_months * 30
t_hours = t_days * 24
t_minutes = t_hours * 60
t_seconds = 3 # t_minutes * 60
t_ns = t_seconds * 1e9

start_ns = time.monotonic_ns()

val = 0
period = 1

current_timescale = 3
current_wave = 1

def change_period(p):
    print('bark',p)
    t_ns = p * 1e9
    start_ns = time.monotonic_ns()

while True:
    new_period = math.ceil((65535 - potentiometer.value + 1) / 1092.25)
    if new_period != period:
        period = new_period
        change_period(period)
        
    timescale_leds[current_timescale].value = True
    wave_leds[current_wave].value = True

    now_ns = time.monotonic_ns()
    lapsed_ns = now_ns - start_ns

    wave_paddle.switch_to_input(pull=digitalio.Pull.DOWN)
    wave_down = wave_paddle.value
    wave_paddle.switch_to_input(pull=digitalio.Pull.UP)
    wave_up = wave_paddle.value
    if not wave_up and not wave_down:
        wave_paddle_state = 'up'
    elif wave_up and wave_down:
        wave_paddle_state = 'down'
    else:
        wave_paddle_state = 'center'

    if lapsed_ns >= t_ns:
        val = 0
        start_ns = now_ns
    else:
        val = lapsed_ns / t_ns

    if current_wave == 1:
        output_val = 1.0 - (math.cos(val*2.0*math.pi)*0.5+0.5)
    elif current_wave == 2:
        output_val = 1.0 - (abs(0.5 - val) * 2)
    elif current_wave == 3:
        output_val = val
    elif current_wave == 4:
        output_val = 1.0 - value
    elif current_wave == 7:
        circle_val = 0
        if val < 0.5:
            circle_val = (math.sin(math.acos(4*val-1))*0.5)+0.5
        else:
            circle_val = (-0.5 * math.sin(math.acos(4*val-3)))-0.5
        output_val = circle_val
    else:
        output_val = 0.0

    voltage_leds[0].duty_cycle = max(0,min(65535, int(max(output_val - 0.5, 0.0) * 2 * 65535)))
    voltage_leds[1].duty_cycle = max(0,min(65535, int((0.5 - min(output_val, 0.5)) * 2 * 65535)))

#     print(period)

    dac.value = int(output_val * 65535)
    
#     time.sleep(0.5)