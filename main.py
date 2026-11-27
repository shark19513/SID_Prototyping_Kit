import time
from pythonosc import osc_server
from pythonosc.dispatcher import Dispatcher
import threading
from pygame import mixer

#TODO: Check behavior with negative values

receive_port    = 9008
ip_address      = "127.0.0.1" # PiRouter = 192.168.1.1

#NOTE: These variables could perhaps go into a dictionary for each sound
osc_data            = 0
min_value           = -1
max_value           = 2
is_playing          = False
volume_link         = False
normalize_volume    = False
loop                = False
prev_volume         = 0
curr_volume         = 0


def handle_osc_data(address, *args):
    global osc_data
    osc_data = args[0]

def start_server():
    dispatcher = Dispatcher()
    dispatcher.map("/osc_data", handle_osc_data)
    server = osc_server.ThreadingOSCUDPServer((ip_address, receive_port), dispatcher)
    print(f"Server listening on {ip_address}:{receive_port}")
    server.serve_forever()


#TODO: Add ValueErrors
def set_min_value():
    global min_value
    print(  "\nENTER        - Set minimum play range value",
            "\nN + ENTER    - Don't set minimum play range value")

    while True:
        user_input = input().lower()

        if user_input == "n":
            min_value = -1 # Set to a value outside the range [0 - 1]
            print("No minimum play range value set")
            break
        elif not user_input:
            min_value = osc_data
            print(f"Minimum play range value set to {osc_data}")
            break
        else:
            print("Illegal input, try again")


def set_max_value():
    global max_value
    print(  "\nENTER        - Set maximum play range value",
            "\nN + ENTER    - Don't set maximum play range value")

    while True:
        user_input = input().lower()

        if user_input == "n":
            max_value = 2 # Set to a value outside the range [0-1]
            print("No maximum play range value set")
            break
        elif not user_input:
            max_value = osc_data
            print(f"Maximum play range value set to {osc_data}")
            break
        else:
            print("Illegal input, try again")


def set_volume_link():
    global volume_link
    print( "\nLink OSC data input to volume? (Y/N) + ENTER")

    while True:
        user_input = input().lower()

        if user_input == "y":
            volume_link = True
            print("OSC data input linked to volume")
            set_normalization()
            break
        elif user_input == "n":
            volume_link = False
            print("OSC data input not linked to volume")
            break
        else:
            print("Illegal input, try again")


def set_normalization():
    global normalize_volume
    print("\nNormalize? (Y/N) + ENTER")

    while True:
        user_input = input().lower()

        if user_input == "y":
            normalize_volume = True
            print("Normalization on")
            break
        elif user_input == "n":
            normalize_volume = False
            print("Normalization off")
            break
        else:
            print("Illegal input, try again")


def set_loop():
        global loop
        print("\nLoop? (Y/N) + ENTER")

        while True:
            user_input = input().lower()

            if user_input == "y":
                loop = True
                print("Loop on")
                break
            elif user_input == "n":
                loop = False
                print("Loop off")
                break
            else:
                print("Illegal input, try again")


# Run OSC server in background thread
server_thread = threading.Thread(target=start_server, daemon=True)
server_thread.start()


mixer.init()
sound = mixer.Sound("audio/ambience_loop.flac")
channel = None
sound.set_volume(1)

# Main processing loop
try:
    set_min_value()     # Ask user for minimum value of play range
    set_max_value()     # Ask user for maximum value of pay range
    set_volume_link()   # Ask user if they want to link the volume to the osc data input
    set_loop()          # Ask user if they want to loop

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

        # Set volume if linked to osc data
        if volume_link and channel is not None and channel.get_busy():
            if normalize_volume:
                # Normalize target volume to [0-1]
                target_volume = (osc_data - min_value) / (max_value - min_value)
            else:
                target_volume = osc_data

            target_volume = max(0.0, min(1.0, target_volume)) # Clamp volume to [0 - 1]

            # Low-pass filter to prevent clicks
            curr_volume = 0.75 * prev_volume + 0.25 * target_volume
            prev_volume = curr_volume

            channel.set_volume(curr_volume)

        time.sleep(0.001)

except KeyboardInterrupt:
    sound.stop()
    print("\nProgram terminated.")