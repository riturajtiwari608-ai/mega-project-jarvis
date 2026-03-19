import speech_recognition as sr
import webbrowser
import pyttsx4
import time

reconizer = sr.Recognizer()
engine = pyttsx4.init()


def speak(text):
    engine.say(text)
    engine.runAndWait()


def processcommand(c):
    if "open google" in c.lower():
        webbrowser.open("https://google.com")
    elif "open facebook" in c.lower():
        webbrowser.open("https://facebook.com")
    elif "open instagram" in c.lower():
        webbrowser.open("https://instagram.com")
    elif "open linkedin" in c.lower():
        webbrowser.open("https://linkedin.com")
    elif "open youtube" in c.lower():
        webbrowser.open("https://youtube.com")
    elif c.lower().startswith("play"):
        word = c.lower().split(" ")[1]
        print(word)
        l = "https://www.youtube.com/results?search_query=" + word
        webbrowser.open(l)
    elif c.lower().startswith("search"):
        word = c.lower().split(" ")[1]
        print(word)
        l = "https://www.google.com/search?q=" + word
        webbrowser.open(l)


if __name__ == "__main__":
    speak("initializing Jarvis....")
    # listen for the wake word jarvis

    while True:
        r = reconizer
        # recognize speech using google
        # obtain audio from microphone
        print("recognizing...")
        try:
            with sr.Microphone() as source:
                print("listining...")
                audio = r.listen(source, timeout=2, phrase_time_limit=3)
            word = r.recognize_google(audio)
            if word.lower() == "jarvis":
                time.sleep(1)
                speak("yes")
                # listen for command
                with sr.Microphone() as source:
                    print("Active Jarvis...")
                    audio = r.listen(source)
                    command = r.recognize_google(audio)
                    processcommand(command)

        except Exception as e:
            print("Error {0}".format(e))
