from machine import Pin,ADC,PWM,I2C
from ssd1306 import SSD1306_I2C
from utime import sleep_ms,sleep,localtime,time
from ntptime import settime
from network import WLAN,STA_IF
from sys import exit
import urequests

"""
Pin List
Pin0+1 | OLED   | SDA SCL
 Pin28 | Keypad | ADC
 Pin27 | LDR    | ADC
 Pin26 | NTC    | ADC
Pin22  | Servo  | GPIO (5V)
Pin21  | PIR    | GPIO (5V)
Pin18  | LED    | GPIO
"""
led=Pin("LED",Pin.OUT)
keypad=ADC(Pin(28))
ldr=ADC(Pin(27)) #1kΩ split
ntc=ADC(Pin(26)) #10kΩ split
servo=PWM(Pin(22))
pir=Pin(21,Pin.IN)
leddim=PWM(Pin(18))

led.value(0)
i2c=I2C(0,sda=Pin(0),scl=Pin(1),freq=400000)
oled=SSD1306_I2C(128,64,i2c)
servo.freq(50)
leddim.freq(1000)
currentpage=0
cycle=0
blinds=0
def servoset(percent): servo.duty_u16(int(1638+65.535*percent))
def ledset(percent): leddim.duty_u16(int(65535*(percent/100)**2))

def post(): #power on self test module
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
    return 0

def main():
    global stopwatch
    post()
    anistart(20)
    blink(250,10)
    carrierpigeon({},None,True)
    wifihandler()
    oled.fill(0)
    pages(-3,[" Connecting to: ",16*" "],1)
    oled.show()
    for i in range(len(wifilist)):
        pages(-3,[" Connecting to: ",f" {wifilist[i][0]:<15}"],1)
        meow=wifihandler(i,15)
        if meow==0:
            for _ in range(16):
                try:
                    clock(True)
                    break
                except OSError:
                    print("oopsie wifi broke 💀")
                    sleep_ms(500)
            else:
                print("damn yo shit fucked up twin LMAOOOO 🫵😹😹😹 cya")
                exit()
            oled.fill_rect(0,8,128,8,0)
            pages(-3,[" Connected to: ",f" {wifilist[i][0]:<15}"],1)
            break
    else:
        print("Wi-Fi Connection Failed. Shutting Down")
        oled.fill(0)
        oled.show()
        led.value(0)
        servoset(0)
        ledset(0)
        print("cya loser 😹💀🔥💯💥")
        exit()
    print("Boot Successful. Rendering GUI...")
    scroll("R",None,pages(-3,[" Connected to:  ",f" {wifi.config('ssid'):<15}"],0),pages(3,readhw(0,0,0,1),0),2,6)
    scroll("R",None,pages(3,readhw(0,0,0,1),0),pages(-4,0,0),2,6)
    sleep_ms(50)
    anipassive(20)
    stopwatch=0 #stopwatch voor gemiddeldes temp en licht en 5m periodiek checken in flocksafety()
    while True:
        flocksafety()
        eepytime()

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
        lux=round((10*(30*light/(65536-light))**1.43),3)
        returnlst.append(min(lux,200000))
    if temp==1:
        temp=round((25+(ntc.read_u16()-32768)/631),3)
        returnlst.append(min(max(temp,-40),125))
    if motion==1 or motion==2:
        activity=pir.value()
        if motion==1:
            returnlst.append(activity) #standaard 0 of 1
        elif motion==2:
            returnlst.append(bool(activity)) #boolean voor csc
    return returnlst #returns list met keypad key, lichtniveau approx, temp ℃, pir-waarde allemaal optioneel

def flocksafety(snapshot=False):
    """als er beweging is logt het vanaf eerste tot laatste motion en
    stopt met actief waarnemen na half uur, checkt om de 5 minuten passief data en
    roept zichzelf ook aan daarvoor tijdens actief waarnemen"""
    global stopwatch
    data=readhw(0,0,0,1)
    if data[0]==1 and not snapshot: #activiteit
        print("Activiteit loggen...")
        starttijd=clock()
        stoptijd=starttijd
        light=0
        temp=0
        stopwatch=0
        timer=1800 #30m activiteit timer
        while True:
            data=readhw(0,1,1,1)
            if stopwatch%300==0:
                flocksafety(snapshot=True)
            stopwatch+=1
            if data[2]==1:
                timer=1800
                light+=(data[0])
                temp+=(data[1])
                stoptijd=clock()
                print("!",end="")
                led.value(1)
                sleep_ms(1000)
            elif data[2]==0:
                light+=(data[0])
                temp+=(data[1])
                timer-=1
                print(".",end="")
                led.value(0)
                sleep_ms(1000)
            if timer<=0:
                packet={
                    "start_tijd":f"{starttijd}",
                    "stop_tijd": f"{stoptijd}",
                    "licht_gem":int(light/stopwatch), #gemiddeld licht en temp over activiteit periode
                    "temp_gem":round((temp/stopwatch),1)
                }
                carrierpigeon(packet,"activiteit")
                break
        sleep_ms(1000)
        stopwatch+=1
    else:
        if snapshot or stopwatch%300==0:
            data=readhw(0,1,1,2)
            packet={
                "gemeten_op":clock(),
                "licht":int(data[0]), # approx lux
                "temperatuur":round(data[1],1), # approx ℃
                "beweging":data[2] # pir activiteit
            }
            carrierpigeon(packet,"meting")
            if snapshot:
                return packet
        print(".",end="")
        sleep_ms(1000)
        stopwatch+=1
        led.value(0)

def eepytime():
    readhw(0,1,0,0)

def wifihandler(meow=-1,wait=10):
    global wifilist,wifi
    if meow==-1:
        wifile=open("wifi.txt") #formatting eg. Wi-Fi_Name;Password, haalt networks uit plain txt op pico flash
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
            print("Connection timed out")
            return -1 #bij langer dan "wait" gewacht
    return 0

def carrierpigeon(package,pkgtype,firstrun=False):
    global url,api
    print(package)
    if firstrun:
        file=open("address.txt")
        url=file.readlines()[0]
        file.close()
        file=open("key.txt")
        api=file.readlines()[0]
        file.close()
    else:
        if pkgtype=="meting":
            meow=f"{url}/api/metingen"
        elif pkgtype=="activiteit":
            meow=f"{url}/api/activiteit"
        try:
            woof=urequests.post(meow,json=package,headers={"X-API-Key":api},timeout=30)
            woofcode=woof.status_code
            wooftext=woof.text
            woof.close()
        except OSError:
            print("dawg yo wifi messed up 💀 #RIPBOZO")
            return
        if woofcode==201:
            print("yippie 😹🌺✨🎉")
            return
        elif woofcode==400:
            print("HAAAAAHAAHA JE VELDEN ZIJN VERKEERD LOSER!!!!!!!!!\n",wooftext)
        elif woofcode==401:
            print("Error: Verkeerde API Key")
        elif woofcode==404:
            print("Error: Verkeerd Adres")
        elif woofcode==502 or woofcode==503:
            print("Error: Webserver of Database Uit")

def clock(firstrun=False):
    if firstrun:
        settime()
    else:
        meow=localtime(time())
        woof=f"{meow[0]}-{meow[1]:02d}-{meow[2]:02d}T{meow[3]:02d}:{meow[4]:02d}:{meow[5]:02d}Z"
        return woof #utc tijd dus een uur achter in winter en twee in zomer

#GUI onderdelen
def pages(page,data,show):
    global currentpage,temps
    if page==0:
        pagelist=[
            "\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",
            "=-=-=-=-=-=-=-=-",
            "                ",
            " Hello World!:3 ",
            f" {data[0]}/{data[1]:.2f}/{data[2]:.2f}  ",
            "                ",
            "=-=-=-=-=-=-=-=-",
            "\n   Homepage > \n"]
        if show==1:
            render(pagelist,[4],1)
        return pagelist
    elif page==1:
        pagelist=[
            "\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",
            "=-=-=-=-=-=-=-=-",
            "                ",
            " Temperatuur:   ",
            f" {data[0]:.2f}C          ",
            "                ",
            "=-=-=-=-=-=-=-=-",
            "\n < Page 1/4 > \n"]
        if show==1:
            render(pagelist,[4],1)
        return pagelist
    elif page==2:
        pagelist=[
            "\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",
            "=-=-=-=-=-=-=-=-",
            "                ",
            "Lichtniveau:    ",
            f" {data[0]:.2f} Lux      ",
            "                ",
            "=-=-=-=-=-=-=-=-",
            "\n < Page 2/4 > \n"]
        if show==1:
            render(pagelist,[4],1)
        return pagelist
    elif page==3:
        pagelist=[
            "\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",
            "=-=-=-=-=-=-=-=-",
            " Enable Flock   ",
            " Safety System? ",
            f"  HOLD >S< TO   ",
            "  CONTINUE...   ",
            "=-=-=-=-=-=-=-=-",
            "\n < Page 3/4 > \n"]
        if show==1:
            render(pagelist,[],1)
        return pagelist
    elif page==4:
        pagelist=[
            "\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",
            "=-=-=-=-=-=-=-=-",
            "Credits:        ",
            " Gioele L.V.C.  ",
            " HM Ivy en Roxy ",
            f" S to Shut Down ",
            "=-=-=-=-=-=-=-=-",
            "\n < Page 4/4   \n"]
        if show==1:
            render(pagelist,[],1)
        return pagelist
    elif page==-1:
        pagelist=[
            "\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",
            "=-=-=-=-=-=-=-=-",
            "                ",
            " Press S to     ",
            f" {data} START        ",
            "                ",
            "=-=-=-=-=-=-=-=-",
            "\n   Welcome!   \n"]
        if show==1:
            oled.fill_rect(0,0,128,56,0)
            render(pagelist,[],0)
        return pagelist
    elif page==-2:
        pagelist=[
            "                ",
            "                ",
            "  Hold (S) to   ",
            "  shut down...  ", #verander naar f string met als input str "shut down" of "continue" voor spy mode type shi
            "                ",
            f"  {data}           ",
            "                ",
            "                "]
        render(pagelist,[],1)
        return pagelist
    elif page==-3:
        pagelist=[
            "\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",
            "=-=-=-=-=-=-=-=-",
            "                ",
            f"{data[0]}",
            f"{data[1]}",
            "                ",
            "=-=-=-=-=-=-=-=-",
            "\n Initializing \n"]
        if show==1:
            oled.fill_rect(0,0,128,56,0)
            render(pagelist,[],0)
        return pagelist
    elif page==-4:
        pagelist=[
            "                ",
            "                ",
            "                ",
            "                ",
            "                ",
            "                ",
            "                ",
            "                "]
        if show==1:
            render(pagelist,[],1)
        return pagelist
    elif page==-5:
        pagelist=[
            "   \  \  \      ",
            "    \  \  \     ",
            "     \  \  \    ",
            "      \  \  \   ",
            "      /  /  /   ",
            "     /  /  /    ",
            "    /  /  /     ",
            "   /  /  /      "]
        if show==1:
            render(pagelist,[],1)
        return pagelist

def render(pagelist,live,clear):
    if clear==1:
        oled.fill(0)
    for i in range(len(pagelist)):
        if i in live:
            oled.fill_rect(0,8*i,128,8,0)
            oled.text(pagelist[i],0,8*i)
        else:
            oled.text(pagelist[i],0,8*i)
    oled.show()
    return

def scroll(direction,pageprev,pagecurr,pagenext,top,bottom):
    meow=[]
    if direction=="R":
        for i in range(8):
            meow.append(f"{pagecurr[i]}{pagenext[i]}")
        for x in range(16):
            for y in range(top,bottom):
                oled.fill_rect(0,8*y,128,8,0)
                oled.text(meow[y][0+x:16+x],0,8*y)
            oled.show()
    elif direction=="L":
        for i in range(8):
            meow.append(f"{pageprev[i]}{pagecurr[i]}")
        for x in range(16):
            for y in range(top,bottom):
                oled.fill_rect(0,8*y,128,8,0)
                oled.text(meow[y][16-x:32-x],0,8*y)
            oled.show()

def anistart(ms):
    oled.fill(0)
    oled.show()
    meow=""
    for i in range(8):
        meow="-"+meow
        oled.fill_rect(0,8,128,48,0)
        oled.text(f"{meow}",0,8)
        oled.text(f"{meow}",0,48)
        oled.show()
        sleep_ms(ms//2)
        meow="="+meow
        oled.fill_rect(0,0,128,64,0)
        oled.text(f"{meow}",0,8)
        oled.text(f"{meow}",0,48)
        oled.text("\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",0,i-8)
        oled.text("\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",0,64-i)
        oled.show()
        sleep_ms(ms//2)
    for i in range(8):
        oled.fill_rect(0,57,128,16,0)
        oled.text("\n              \n",0,56)
        oled.text("\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",0,56+i)
        oled.show()
        sleep_ms(ms//2)
    sleep_ms(ms*2)
    oled.text("\n   Welcome!   \n",0,56)
    scroll("L",pages(-1,">",0),pages(-4,0.0,0),[],3,6)
def anipassive(ms):
    meow="=-=-=-=-=-=-=-=-"
    for i in range(16):
        oled.fill_rect(0,0,128,16,0)
        oled.fill_rect(0,48,128,16,0)
        meow=meow[1:]
        oled.text(f"{meow}",0,8)
        oled.text(f"{meow}",0,48)
        oled.text("\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",0,0-i)
        oled.text("\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n",0,56+i)
        oled.show()
        sleep_ms(ms//2)
    sleep_ms(ms*2)
    oled.fill(0)
    oled.show()
    return

def blink(ms,poll):
    while True:
        for _ in range(poll):
            if readhw(1,0,0,0)[0]=="S":
                return
            pages(-1,">",1)
            sleep_ms(ms//poll)
        for _ in range(poll):
            if readhw(1,0,0,0)[0]=="S":
                return
            pages(-1," ",1)
            sleep_ms(ms//poll)
def blink2():
    if stopwatch%20<10:
        return ">S<"
    else:
        return " S "

#TODO:
# trim down pages
# check if blink and blink2 are necessary
# add menu nav and timer for manual flock selection

main()