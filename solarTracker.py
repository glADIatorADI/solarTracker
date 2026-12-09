import time
import lgpio
import serial
from ina219 import INA219
from ina219 import DeviceRangeError
from gpiozero import Servo, Device
from gpiozero.pins.lgpio import LGPIOFactory

# Force gpiozero to use the Pi 5's native lgpio backend
Device.pin_factory = LGPIOFactory(chip=4)

# ==========================================
# 1. HARDWARE SETUP & INITIALIZATION
# ==========================================

PINS = {
    "FL": 17, 
    "L": 27,  
    "C": 22,  
    "R": 23,  
    "FR": 24  
}

servo = Servo(18) 
servo_pos = 0.0   
SERVO_STEP = 0.15 

try:
    chip = lgpio.gpiochip_open(4)
except Exception:
    chip = lgpio.gpiochip_open(0)

# Initialize Bluetooth HC-05
try:
    bt = serial.Serial('/dev/serial0', 9600, timeout=1)
    bt_active = True
    print("HC-05 Bluetooth initialized on Serial0.")
except Exception as e:
    bt_active = False
    print(f"WARNING: HC-05 not detected! Error: {e}")

# Initialize INA219
try:
    ina = INA219(0.1, busnum=1)
    ina.configure()
    ina_active = True
    print("INA219 initialized successfully.")
except Exception as e:
    ina_active = False
    print(f"WARNING: INA219 not detected! Error: {e}")

print("\nStarting Fast Solar Tracking...")
print("IMPORTANT: Smaller LDR numbers mean BRIGHTER light.\n")
print("=" * 65)

# ==========================================
# 2. OPTIMIZED LDR TIMING FUNCTION
# ==========================================

def read_raw_rc_time(pin_num):
    try:
        lgpio.gpio_free(chip, pin_num)
    except Exception:
        pass
        
    lgpio.gpio_claim_output(chip, pin_num, level=0)
    time.sleep(0.01) 
    
    lgpio.gpio_free(chip, pin_num)
    lgpio.gpio_claim_input(chip, pin_num)
    
    start_time = time.time()
    
    while lgpio.gpio_read(chip, pin_num) == 0:
        if (time.time() - start_time) > 0.05:
            lgpio.gpio_free(chip, pin_num)
            return 0.05
            
    end_time = time.time()
    lgpio.gpio_free(chip, pin_num)
    return end_time - start_time

# ==========================================
# 3. MAIN EXECUTION LOOP
# ==========================================

try:
    while True:
        # --- A. Read INA219 ---
        v = 0.0
        p = 0.0
        if ina_active:
            try:
                v = ina.voltage()
                i = ina.current()
                p = ina.power()
                print(f"SOLAR OUTPUT -> {v:.2f} V | {i:.1f} mA | {p:.1f} mW")
            except Exception:
                print("SOLAR OUTPUT -> Read Error!")
        
        # --- B. Read LDR Sensors ---
        t_fl = read_raw_rc_time(PINS["FL"])
        t_l  = read_raw_rc_time(PINS["L"])
        t_c  = read_raw_rc_time(PINS["C"])
        t_r  = read_raw_rc_time(PINS["R"])
        t_fr = read_raw_rc_time(PINS["FR"])
        
        print(f"LDR CHARGE   -> FL:{t_fl:.4f}s | L:{t_l:.4f}s | C:{t_c:.4f}s | R:{t_r:.4f}s | FR:{t_fr:.4f}s")
        
        # --- C. Tracking Logic ---
        left_avg_time = (t_fl + t_l) / 2
        right_avg_time = (t_fr + t_r) / 2
        
        time_diff = abs(left_avg_time - right_avg_time)
        dynamic_threshold = ((left_avg_time + right_avg_time) / 2) * 0.25
        
        action_terminal = "HOLD POSITION (Centered)"
        action_bt = "HOLD"
        
        if time_diff > dynamic_threshold:
            if left_avg_time < right_avg_time:
                action_terminal = "MOVE LEFT  <<<"
                action_bt = "LEFT"
                servo_pos = min(1.0, servo_pos + SERVO_STEP)
            else:
                action_terminal = "MOVE RIGHT >>>"
                action_bt = "RIGHT"
                servo_pos = max(-1.0, servo_pos - SERVO_STEP)
                
            servo.value = servo_pos
        else:
            servo.value = None 
            
        print(f"SERVO ACTION -> {action_terminal}")
        print("-" * 65)
        
        # --- D. Send Data to Phone ---
        if bt_active:
            bt_msg = f"SOLAR: {v:.2f}V {p:.1f}mW | SERVO: {action_bt}\r\n"
            bt.write(bt_msg.encode('utf-8'))
            
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\nTracking stopped.")
finally:
    servo.detach() 
    lgpio.gpiochip_close(chip)
    if bt_active:
        bt.close()
    print("Hardware released.")
