from machine import Pin,ADC,PWM,I2C
from ssd1306 import SSD1306_I2C
from utime import sleep_ms,sleep,localtime,time
from ntptime import settime
from network import WLAN,STA_IF
import urequests

"""
Pin List
Pin0+1 | OLED   | SDA SCL
 Pin28 | Keypad | ADC
 Pin27 | LDR    | ADC
 Pin26 | NTC    | ADC
Pin22  | Servo  | GPIO (5V)
Pin21  | PIR    | GPIO (5V)
# Pin? | LED    | GPIO
"""
led=Pin("LED",Pin.OUT)
keypad=ADC(Pin(28))
ldr=ADC(Pin(27)) #100Ω split
ntc=ADC(Pin(26)) #10kΩ split
servo=PWM(Pin(22))
pir=Pin(21,Pin.IN)

led.value(0)
i2c=I2C(0,sda=Pin(0),scl=Pin(1),freq=400000)
oled=SSD1306_I2C(128,64,i2c)
servo.freq(50)
def servoset(percent): servo.duty_u16(int(1638+65.54*percent))

def post():
    print("meow world hello everynyan")
    oled.text(f"  meow world!!  ",0,24)
    oled.show()
    print("> Press any key to continue...")
    while readhw()[0]=="N":
        sleep_ms(50)
    print("> Waiting for PIR motion input...")
    while readhw()[3]==0:
        sleep_ms(200)
    print("PIR motion input detected.")
    print("> Press S if servo moves.")
    for _ in range(5):
        servoset(0)
        sleep_ms(500)
        servoset(100)
        for _ in range(100):
            if readhw()[0]=="S":
                break
            sleep_ms(50)
        else:
            continue
        break
    else:
        print("Hardware test failed. No servo output confirmation.")
        return -1
    print("Servo output confirmed.")
    data=readhw()
    print(f"Temperature: {data[1]}\nLight: {data[2]}")
    for _ in range(150):
        meow=readhw()[3]
        print(meow,end=" ")
        if meow==1:
            led.value(1)
        else:
            led.value(0)
        sleep_ms(100)
    return 0

def boot():
    # post()
    wifihandler()
    oled.fill(0)
    oled.text(" Connecting to: ",0,8)
    oled.show()
    for i in range(len(wifilist)):
        oled.fill_rect(8,16,116,8,0)
        oled.text(f" {wifilist[i][0]:<15}",0,16)
        oled.show()
        meow=wifihandler(i,15)
        if meow==0:
            clock(True)
            oled.fill_rect(0,8,128,8,0)
            oled.text(" Connected to:  ",0,8)
            oled.show()
            oled.text(" Temp Utrecht:  ",0,32) #temporary test om internetverbinding te checken
            livetemp=urequests.get("https://api.open-meteo.com/v1/forecast?latitude=52.2027&longitude=4.8923&current=temperature_2m").json()["current"]["temperature_2m"]
            oled.text(f" {livetemp}C",0,40)
            oled.show()
            break
    else:
        print("Wi-Fi Connection Failed. Shutting Down")
        oled.fill(0)
        oled.show()
        return -1
    idle()
    print("yippie")

def readhw(key=1,light=1,temp=1,motion=1):
    returnlst=[]
    if key==1:
        key=keypad.read_u16()
        if key<5000:
            returnlst.append("L")
        elif key<15000:
            returnlst.append("U")
        elif key<27000:
            returnlst.append("D")
        elif key<40000:
            returnlst.append("R")
        elif key<57000:
            returnlst.append("S")
        else:
            returnlst.append("N")
    if light==1:
        light=ldr.read_u16()
        returnlst.append(round((10*(300*light/(65536-light))**1.43),3))
    if temp==1:
        returnlst.append(round((25+(ntc.read_u16()-32768)/631),3))
    if motion==1:
        returnlst.append(pir.value())
    elif motion==2:
        motion=pir.value()
        if motion==0:
            returnlst.append(False)
        elif motion==1:
            returnlst.append(True)
    return returnlst #returns list met keypad key, temp ℃, lichtniveau approx, pir-waarde allemaal optioneel

def idle(intervals=6): #basis voor om de 5 minuten checken en data printen alvast ipv naar database, na half uur auto stop
    for _ in range(intervals): #6 cycles van 300s (5m) is half uur voor nu
        data=readhw(0,1,1,2)
        packet={}
        packet["gemeten_op"]=clock()
        packet["licht"]=round(data[0],1) #approx lux
        packet["temperatuur"]=round(data[1],1) #approx ℃
        packet["beweging"]=data[2] #pir activiteit
        print(packet) #nog te sturen ipv printen
        sleep(300)

def wifihandler(meow=-1,wait=10):
    global wifilist,wifi
    if meow==-1:
        wifile=open("wifi.txt") #formatting eg. Wi-Fi_Name;Password, haalt networks uit plain txt
        wifis=wifile.readlines()
        wifilist=[]
        for i in wifis:
            wifilist.append(i.strip().split(";"))
        wifi=WLAN(STA_IF)
        wifi.active(True)
        wifile.close()
    else:
        wifi.disconnect()
        wifi.connect(wifilist[meow][0],wifilist[meow][1])
        laststatus=None
        for _ in range(wait*2):
            status=wifi.status()
            statusinfo={
                3:"Wi-Fi Connected [CYW43_LINK_UP]",
                2:"Waiting for IP Address... [CYW43_LINK_NOIP]",
                1:"Starting connection... [CYW43_LINK_JOIN]",
                0:"Wi-Fi Disconnected [CYW43_LINK_DOWN]",
                -1:"Connection/failure timeout [CYW43_LINK_FAIL]",
                -2:"Network not found [CYW43_LINK_NONET]",
                -3:"Wrong password or unsupported network [CYW43_LINK_BADAUTH]"}
            if status!=laststatus:
                print(statusinfo[status])
                laststatus=status
            if status==3:
                break
            elif status<0:
                return -1 #bij error
            elif status<3:
                sleep_ms(500)
        else:
            return -1 #bij langer dan "wait" gewacht
    return 0

def clock(firstrun=False):
    if firstrun==True:
        settime()
    else:
        meow=localtime(time())
        woof=f"{meow[0]}-{meow[1]:02d}-{meow[2]:02d}T{meow[3]:02d}:{meow[4]:02d}:{meow[5]:02d}Z"
        return woof

boot()