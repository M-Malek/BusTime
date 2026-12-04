from src.zip_managing.zip_parser import zip_parser
from src.zip_managing.zip_stops_parser import zip_parser_stops
from src.zip_managing.zip_shapes_reader import shape_parser
from src.zip_managing.zip_saver import s3_checker, save_data, empty_s3
from src.zip_managing.zip_gather import zip_downloading
from src.zip_managing.zip_reader import ZIPReader
from boto3 import client
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from ztm_tools.logging.logger import main_logger
from pymongo.errors import ConnectionFailure
import os
import json
#from trash.checksum_checker import checksum_checker
from botocore.config import Config
from ztm_tools.mongo_tools.mongo_connect import create_mongo_connection
from ztm_tools.s3_manager.s3_connect import s3_connect
from ztm_tools.s3_manager.save_data.data_saver import save_data_in_bucket
from src.garbage_collector import garbage_collector

def db_connector():
    # Function multiplied - to be moved to own lib
    counter = 0
    while counter <= 3:
        try:
            client = MongoClient(os.getenv("MONGO_URI"), server_api=ServerApi('1'))
            client.admin.command('ping')
            return client
        except ConnectionFailure as e:
            main_logger("error", f"Connection with MongoDB cannot be established: {e}. "
                                 f"\n Reconnecting: attempt {counter}")
        except Exception as e:
            main_logger("error", f"Error during connection with MongoDB: {e}. \n Reconnecting: attempt {counter}")
        counter -= 1


def job_stops(url):
    """Load and save in MongoDB all stops data"""
    # source = zip_downloading(os.getenv("DC_ZIP_URL"))
    source = zip_downloading(url)
    data = ZIPReader(source)
    stops_data = zip_parser_stops(data)

    # print("Debug:")
    # print(stops_data)
    con = create_mongo_connection(os.getenv("MONGO_URI"))
    db_set = con["Poznan"]
    collection = db_set["Stops"]
    collection.drop()
    collection.insert_many(stops_data)
    con.close()
    main_logger("info", "Downloaded stops saved in MongoDB")


def job_shapes(url):
    """Load and save to S3 all shapes data"""

    bucket_name = os.getenv("S3_BUCKET")
    bucket_prefix = "shapes"
    source = zip_downloading(os.getenv("DC_ZIP_URL"))
    source = zip_downloading(url)
    data = ZIPReader(source)

    s3 = s3_connect()
    #a = input("wait")

    shapes_data = shape_parser(data)
    # file_key = f"{bucket_prefix}-shapes.json"
    for shape, shape_data in shapes_data.items():
        # print(shape)
        # print("\n")
        # print(shape_data)
        save_data_in_bucket(s3, bucket_name, bucket_prefix, shape, shape_data)
        # a = input()

    s3.close()

def job_schedules(url):
    """Main schedules action"""
    config = Config(
        connect_timeout=3,
        read_timeout=5,
        retries={'max_attempts': 3}
    )
    s3 = client(
        "s3",
        endpoint_url=os.getenv("S3_ENDPOINT"),
        aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
        config=config
    )
    stoptimes_data = zip_parser(url)
    job_shapes(url)
    save_data(s3, stoptimes_data)
    garbage_collector()

def job_empty():
    config = Config(
        connect_timeout=3,
        read_timeout=5,
        retries={'max_attempts': 3}
    )
    s3 = client(
        "s3",
        endpoint_url=os.getenv("S3_ENDPOINT"),
        aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
        config=config
    )
    empty_s3(s3)
