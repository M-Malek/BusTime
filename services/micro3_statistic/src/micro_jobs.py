"""
Micro3 jobs
@M-Malek
"""

from src.mongo_service.vehicle_location_importer import (
    delete_processed_vehicle_documents,
    vehicle_trip_keys,
    vehicles_data_downloader,
)
from src.data_processing.process_trip import process_trip
from src.data_processing.calculate_statistic import calculate_statistic
from src.mongo_service.save_calculations import (
    save_calculations,
    save_vehicle_cursor,
)
from ztm_tools.s3_manager.download_data.file_downloader import download_data_lines
from src.mongo_service.trips_data_importer import trips_data_importer
from src.mongo_service.take_mongo_data import take_mongo_data
from src.data_processing.process_line import process_line
from ztm_tools.logging.reporter import reporter
import pandas as pd
#  Remember: after downloading data from ZTM Micro 3 has to give info to Micro 2 - replace data!
def job_statistic():
    """
    Main microservice 3 job: statistic
    :return:
    """
    """
    TODO:
    1. Import data from mongo
    2. Organize data by route_id
    3. For each set of organized data: - its data of single route
    4. Group data by trip_id
    5. Load file with schedules from S3
    6. Find trip_id in S3 data
    7. Pair timestamp of entry from Mongo with timestamp of S3 data
    8. Calculate delay and add to list of delays
    9. Next create: median and mean of entries
    10. Find biggest delay
    11. Save data in Mongo for given vehicle
    12. Send message to SQS form Microservice 2?
    """

    # Start the reporting interval and check it throughout trip processing.
    reporter()

    # Read and process only rows newer than each trip's saved source cursor.
    schedules_by_route = {}
    for key_document in vehicle_trip_keys():
        reporter()
        trip_id = key_document["_id"]["trip_id"]
        route_id = key_document["_id"]["route_id"]
        current_trip = take_mongo_data(trip_id, route_id)
        vehicles = list(vehicles_data_downloader(
            trip_id=trip_id,
            route_id=route_id,
            last_timestamp=current_trip.last_processed_vehicle_timestamp,
            last_id=current_trip.last_processed_vehicle_id,
        ))
        if not vehicles:
            continue

        if route_id not in schedules_by_route:
            schedules_by_route[route_id] = download_data_lines(route_id)
        schedules_df = schedules_by_route[route_id]
        trip_df = pd.DataFrame(vehicles)
        processed_trip = process_trip(
            (route_id, trip_df),
            schedules_df,
            current_trip=current_trip,
            new_cursor=vehicles[-1],
        )
        if processed_trip is None:
            # Keep source documents for retry; cursor remains unchanged.
            continue

        calculations = calculate_statistic(
            processed_trip,
            schedules_df,
            observations=processed_trip.new_observations,
        )
        save_result = save_calculations(
            calculations,
            include_vehicle_cursor=False,
        )
        reporter()
        if save_result is not None and save_result.acknowledged:
            document_ids = [item["_id"] for item in vehicles]
            deleted_count = delete_processed_vehicle_documents(document_ids)
            if deleted_count == len(document_ids):
                cursor_result = save_vehicle_cursor(calculations)
                if (
                    cursor_result is None
                    or not cursor_result.acknowledged
                    or cursor_result.matched_count != 1
                ):
                    raise RuntimeError(
                        f"Could not save vehicle cursor for trip_id={trip_id}"
                    )
            else:
                raise RuntimeError(
                    f"Deleted {deleted_count} of {len(document_ids)} Vehicles "
                    f"documents for trip_id={trip_id}"
                )

    # 4. Calculate line statistic from all saved TripProgress records.
    trips = trips_data_importer()
    result = process_line(trips)
    reporter()
    return result

# def job_statistic():
#     """
#     Main microservice 3 job: statistic
#     :return:
#     """
#     """
#     TODO:
#     1. Import data from mongo
#     2. Organize data by route_id
#     3. For each set of organized data: - its data of single route
#     4. Group data by trip_id
#     5. Load file with schedules from S3
#     6. Find trip_id in S3 data
#     7. Pair timestamp of entry from Mongo with timestamp of S3 data
#     8. Calculate delay and add to list of delays
#     9. Next create: median and mean of entries
#     10. Find biggest delay
#     11. Save data in Mongo for given vehicle
#     12. Send message to SQS form Microservice 2?
#     """
#     # 1. Import data from mongo - vehicles_pos
#     vehicles_pos = vehicles_data_downloader()
#     # 2. Organize data by route_id
#     organized_vehicles = organize_vehicles_data(vehicles_pos)
#     # 3. For schedule with given route_id (route_id is the number of ZTM line, e.g. 1, 7, 11, 190, 167
#     for route_id, route_df in organized_vehicles:
#         # Group data by trip_id (trip_id is an id describing route of vehicle with stop times)
#         organized_vehicles_trips = route_df.groupby("trip_id")
#         line_number = route_id[0]
#         # Load data from S3 for examined route_id:
#         #print(line_number)
#         #schedules_df = download_s3_data(line_number)
#         schedules_df = download_data_lines(line_number)
#         # schedules_df has all information from .json file. Now it's simple: compare data from Mongo and .json files
#         for trip in organized_vehicles_trips:
#             # Process trip
#             # print(f"Przekazuje do analizy trip: {trip}")
#             processed_trip = process_trip(trip, schedules_df)
#             # Calculate statistic data
#             calculations = calculate_statistic()
#             # Save calculations result
#             save_calculations(calculations)
#             # print(trip)
