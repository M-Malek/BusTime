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
    message_consumer('m3', 'events', FUNCTION_MAP)
    sleep(600)

if __name__ == "__main__":
    main()
