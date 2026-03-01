import os
from dotenv import load_dotenv
import snowflake.connector

load_dotenv()

ctx = snowflake.connector.connect(
    user="SVC_TRANSFORMER",
    password=os.getenv("SVC_TRANSFORMER_PASSWORD"),
    account=os.getenv("ACCOUNT_ID"),
)
cursor = ctx.cursor()

try:
    # Set session context
    cursor.execute("USE ROLE TRANSFORMER_FR")
    cursor.execute("USE DATABASE IOT_DB")
    cursor.execute("USE SCHEMA BRONZE")

    # Create the stream observing raw data inflow
    cursor.execute("""
        CREATE OR REPLACE STREAM IOT_DB.BRONZE.raw_iot_data_strm
          ON TABLE IOT_DB.BRONZE.raw_iot_data
          APPEND_ONLY = TRUE
    """)
    print('Stream created')

    # Create task structuring raw data
    cursor.execute(
        """
        CREATE OR REPLACE TASK IOT_DB.BRONZE.bronze_to_silver_measurements_tsk
          SCHEDULE = '1 minute'
          WAREHOUSE = IOT_WH
          WHEN SYSTEM$STREAM_HAS_DATA('IOT_DB.BRONZE.RAW_IOT_DATA_STRM')
        AS
        MERGE INTO IOT_DB.SILVER.measurements AS s
        USING (
            SELECT
                raw_payload:sensor::int                             AS sensor,
                TO_TIMESTAMP_TZ(raw_payload:timestamp::number, 3)   AS timestamp,
                raw_payload:value1::float                           AS value1,
                ingested_at                                         AS bronze_load_ts,
                CURRENT_TIMESTAMP()                                 AS silver_load_ts
            FROM IOT_DB.BRONZE.raw_iot_data_strm
            WHERE METADATA$ACTION = 'INSERT'
            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY 
                    raw_payload:sensor::int,
                    raw_payload:timestamp
                ORDER BY ingested_at DESC
            ) = 1
        ) AS b
        ON  s.sensor = b.sensor
        AND s.timestamp = b.timestamp
        WHEN MATCHED THEN UPDATE SET
            s.value1         = b.value1,
            s.bronze_load_ts = b.bronze_load_ts,
            s.silver_load_ts = b.silver_load_ts
        WHEN NOT MATCHED THEN INSERT (
            sensor, timestamp, value1, bronze_load_ts, silver_load_ts
        ) VALUES (
            b.sensor, b.timestamp, b.value1, b.bronze_load_ts, b.silver_load_ts
        )
        """,
    )

    # Enable the task
    cursor.execute("ALTER TASK IOT_DB.BRONZE.bronze_to_silver_measurements_tsk RESUME")
    print("Created task")

except Exception as e:
    print(f"Exception in the script:\n{e}")
finally:
    cursor.close()
    ctx.close()
print("Script completed")
