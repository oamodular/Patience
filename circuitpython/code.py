# I think the issue is that when the period changes, you're setting
# last_altered_ns, so effectively the time within the period gets reset
# instead of changing the period while having it resume from the
# current phase within the current period. You're adding
# back 'val_offset', which makes the value it picks up at correct, but
# the phase isn't right.

# There's a few ways you can try fixing this, maybe try computing a
# phase_offset instead of a val_offset, where the phase_offset is used
# as 'lapsed_ns = now_ns - last_altered_ns + phase_offset' and the
# phase_offset is computed such that when now_ns and last_altered_ns
# are equal (ie lapsed_ns = phase_offset) that val won't change when
# the new period kicks in.

# Another route would be to switch to an accumulator for 'lapsed_ns'
# where you compute a velocity amount based off the period, and you
# advanced the clock by 'velocity * time_delta' on each
# process_paddles.

import math
import random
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

val = 0
rnd_val = random.random()
val_offset = 0
last_altered_ns = time.monotonic_ns()
period = 1
new_cycle = False

wave_paddle_state = 'center'
timescale_paddle_state = 'center'

# TIME RANGES
# 0 = Hertz
# 1 = Seconds
# 2 = Minutes
# 3 = Hours
# 4 = Days
# 5 = Months
# 6 = Years
# 7 = Decades, Not accessible right now
current_timescale = 1

# WAVEFORMS
# 0 = Random
# 1 = Sinusoid
# 2 = Triangle
# 3 = Ramp Up
# 4 = Ramp Down
# 5 = Square
# 6 = Trigger
# 7 = Circular, Not accessible right now
current_wave = 1

def change_period(p):
    global val_offset, last_altered_ns, t_ns
    last_altered_ns = time.monotonic_ns()
    val_offset = val
    t_ns = p * 1e9
    print('bark', p, val)

def process_waveform(x):
    global rnd_val
    if current_wave == 0:
        if new_cycle:
            print('new random!')
            rnd_val = random.random()
        return rnd_val;
    elif current_wave == 1:
        return 1.0 - (math.cos(x*2.0*math.pi)*0.5+0.5);
    elif current_wave == 2:
        return 1.0 - (abs(0.5 - x) * 2);
    elif current_wave == 3:
        return x;
    elif current_wave == 4:
        return 1.0 - x;
    elif current_wave == 5:
        if x < 0.5:
            return 0;
        else:
            return 1;
    elif current_wave == 6:
        if new_cycle:
            return 1;
        else:
            return 0;
    elif current_wave == 7:
        if x < 0.5:
            return (math.sin(math.acos(4*x-1))*0.5)+0.5;
        else:
            return (-0.5 * math.sin(math.acos(4*x-3)))-0.5;
    else:
        return 0.0;

def process_paddles(paddle):
    paddle.switch_to_input(pull=digitalio.Pull.DOWN)
    paddle_down = paddle.value
    paddle.switch_to_input(pull=digitalio.Pull.UP)
    paddle_up = paddle.value
    if not paddle_up and not paddle_down:
        return 'up';
    elif paddle_up and paddle_down:
        return 'down';
    else:
        return 'center';

while True:
    # Scale the potentiometer to integers 1-60
    new_period = math.ceil((65535 - potentiometer.value + 1) / 1092.25)
    # Only call the method when the period changes BY TWO
    if abs(new_period-period) > 0:
        period = new_period
        change_period(period)


    new_wave_paddle_state = process_paddles(wave_paddle)
    if new_wave_paddle_state != wave_paddle_state:
        if new_wave_paddle_state == 'up':
            wave_leds[current_wave].value = False
            current_wave = (current_wave - 1) % 7
        elif new_wave_paddle_state == 'down':
            wave_leds[current_wave].value = False
            current_wave = (current_wave + 1) % 7
    wave_paddle_state = new_wave_paddle_state
        
    timescale_leds[current_timescale].value = True
    wave_leds[current_wave].value = True

    now_ns = time.monotonic_ns()
    lapsed_ns = now_ns - last_altered_ns

    if lapsed_ns >= t_ns:
        val = 0
        last_altered_ns = now_ns
        new_cycle = True
    else:
        val = lapsed_ns / t_ns
        new_cycle = False

    val = (val + val_offset)%1

    output_val = process_waveform(val)
 
    voltage_leds[0].duty_cycle = max(0,min(65535, int(max(output_val - 0.5, 0.0) * 2 * 65535)))
    voltage_leds[1].duty_cycle = max(0,min(65535, int((0.5 - min(output_val, 0.5)) * 2 * 65535)))

    dac.value = int(output_val * 65535)
    
    # time.sleep(0.5)