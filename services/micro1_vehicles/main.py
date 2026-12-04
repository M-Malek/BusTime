"""
Microservice no. 1 - Vehicle time and position collector
Respond for collecting and saving in DB current vehicle position in given time period (now 30 sec.)
@M-Malek
"""
# Libs:
import time

from dotenv import load_dotenv
from src.micro_jobs import job_data_download
from src.garbage_collector import garbage_collector

load_dotenv("config.env")

def main(action=True):
    """
    Main Microservice 1 action loop
    :return: default Microservice 1 workflow
    """
    while action:
        job_data_download()
        garbage_collector()
        # print("Test")
        # consume()  # consume turned off - do not use micro1 to wipeout data from database!
        time.sleep(30)  # change to 15 seconds! why? one data runtime take 15 seconds


if __name__ == "__main__":
    main()
    #consume()
