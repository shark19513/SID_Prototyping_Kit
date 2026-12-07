import time
from pythonosc import osc_server
from pythonosc.dispatcher import Dispatcher
import threading
from pygame import mixer

from flask import Flask, render_template, redirect, url_for, request


#==================================================================================
receive_port    = 9008
ip_address      = "127.0.0.1" # PiRouter = 192.168.1.1



#NOTE: These variables could perhaps go into a dictionary for each sound
osc_data            = 0
min_value           = 0
max_value           = 1
is_playing          = False
volume_link         = False
normalize_volume    = False
loop                = False
prev_volume         = 0
curr_volume         = 0


""" --------- OSC communication functions --------- """

def handle_osc_data(address, *args):
    global osc_data
    osc_data = args[0]


def start_server():
    dispatcher = Dispatcher()
    dispatcher.map("/osc_data", handle_osc_data)
    server = osc_server.ThreadingOSCUDPServer((ip_address, receive_port), dispatcher)
    print(f"Server listening on {ip_address}:{receive_port}")
    server.serve_forever()



""" --------- Configuration setting functions --------- """

def reset_play_range():
    global min_value
    global max_value
    min_value = 0
    max_value = 1


def set_min_value():
    global min_value
    min_value = max(0.0, min(osc_data, 1.0))
    print("Min value: ", min_value)


def set_max_value():
    global max_value
    max_value = max(0.0, min(osc_data, 1.0))
    print("Max value: ", max_value)


def set_volume_link(link_state):
    global volume_link
    volume_link = link_state
    print("Link state: ", volume_link)


def set_normalization(normalize_state):
    global normalize_volume
    normalize_volume = normalize_state
    print("Normalization state: ", normalize_volume)


def set_loop(loop_state):
        global loop
        loop = loop_state
        print("Loop state: ", loop)



#==========================FLASK THREAD==============================
app = Flask(__name__)

def run_flask_app():
    app.run(debug=False)

flask_thread = threading.Thread(target=run_flask_app, daemon=True)
flask_thread.start()

#============================FLASK CODE===============================

@app.route('/', methods=["POST", "GET"])
def index():
    return render_template('index.html', subPages = subPages)


@app.route('/<page>', methods=["POST", "GET"])
def subPage(page):

    if request.method == "POST":
        if 'resetStartValue' in request.form:
            set_min_value()
        elif 'resetStopValue' in request.form:
            set_max_value()
        elif 'linkSelect' in request.form:
            #TODO - fixme - this is not very nice, but it will be
            if(request.form["linkSelect"] == "none"): link_state = False
            else: link_state = True

            set_volume_link(link_state)
        elif 'audioFileSelect' in request.form:
            #todo - does nothing now
            doNothing()
        elif 'loop' in request.form:
            #todo - also ugly
            set_loop(not loop)
        elif 'normalise' in request.form:
            #todo - not very nice either, but this is just to make it work rn
            set_normalization(not normalize_volume)
        elif 'audioChannelSelect' in request.form:
            #todo - does nothing now
            doNothing()
        else: error()

    #===============================ROUTING=================================
    if page == '/':
        return render_template('index.html')
    elif page in subPages:
        return render_template('page.html', page = page,
                               links = links,
                               audioFiles = audioFiles,
                               audioChannels = audioChannels,
                               settings = settings
                               )
    else:
        return render_template('pageNotFound.html', page = page)



def doNothing():
    print("nothing")
def error():
    print("error")

#========================Variables============================

#use class to make this buildable for multiple sensors?
settings = {
    "sensor": "sensor1",
    "startValue": -1,
    "stopValue": 1,
    "link": "gain",
    "audioFile": "file1.wav",
    "loopBool": True,
    "normaliseBool": True,
    "audioChannel": 1
}

#========================dropdown options=============================
links = ["none", "gain"]
audioFiles = ["file1.wav", "file2.wav", "file3.wav"]
audioChannels = ["1", "2", "3"]

#======================Usable links==================================
subPages = ["sensor1", "sensor2", "sensor3"]

#========================================END FLASK======================================================================




# Run OSC server in background thread
server_thread = threading.Thread(target=start_server, daemon=True)
server_thread.start()



mixer.init()
sound = mixer.Sound("audio/ambience_loop.flac")
channel = None
sound.set_volume(1)



""" ---------- Main processing loop ---------- """
try:
    while True:
        #TODO: no sound plays when min value is larger than max value

        in_range = min_value < osc_data < max_value

        # If inside range and not already playing, play as either loop or oneshot
        if in_range:
            if channel is None or not channel.get_busy():
                channel = sound.play(-1 if loop else 0)
        # If outside range, only stop the sound if it's looping
        elif loop:
                if channel is not None and channel.get_busy():
                    channel.stop()
                channel = None
        # If the sound is not looping it finishes on its own

        # Set volume if linked to osc data #TODO: Consider a way to reverse the direction of the volume
        if volume_link and channel is not None and channel.get_busy():
            if normalize_volume:
                # Normalize target volume to [0-1]
                target_volume = (osc_data - min_value) / (max_value - min_value)
            else:
                target_volume = osc_data

            # Clamp volume to [0 - 1]
            target_volume = max(0.0, min(1.0, target_volume))

            # Low-pass filter to prevent clicks
            curr_volume = 0.75 * prev_volume + 0.25 * target_volume
            prev_volume = curr_volume

            channel.set_volume(curr_volume)

        time.sleep(0.001)

except KeyboardInterrupt:
    sound.stop()
    print("\nProgram terminated.")