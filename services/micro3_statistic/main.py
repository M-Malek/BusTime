"""
Micro3 - creating lines statistics
@M-Malek
"""

from dotenv import load_dotenv
from src.micro_jobs import job_statistic
from ztm_tools.sqs.consume.consumer import message_consumer

load_dotenv("config.env")


FUNCTION_MAP = {
    "statistic": job_statistic,
}


def main():
    message_consumer('m3', 'events', FUNCTION_MAP)
    #data = download_s3_data("1")
    #job_statistic()

def test_main():
    """Test main function - only form using with local Docker container"""
    from time import sleep
    from datetime import datetime
    from ztm_tools.logging.logger import main_logger
    time1 = datetime.now()
    main_logger("info","Started searching for a message")
    message_consumer('m3', 'events', FUNCTION_MAP)
    time2 = datetime.now()
    main_logger("info",f"Finished searching for a message, message processed with a time:"
                       f"{time2 - time1}")
    sleep(600)

if __name__ == "__main__":
    main()
