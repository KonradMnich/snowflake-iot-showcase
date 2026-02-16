import os
from dotenv import load_dotenv
import snowflake.connector


# Create snowflake context
load_dotenv()
ctx = snowflake.connector.connect(
    user='SVC_SNOWPIPE',
    password=os.getenv('SVC_SNOWPIPE_PASSWORD'),
    account=os.getenv('ACCOUNT_ID')
)

ctx.execute_string(
    """
    USE ROLE LOADER_FR;
    USE DATABASE IOT_DB;
    USE SCHEMA BRONZE;

    -- Create a stage for json files
    CREATE OR REPLACE STAGE iot_stage
    FILE_FORMAT = (TYPE = 'JSON');

    -- Create a pipe which loads the data on refresh command (auto loading from on-premise not possible)
    CREATE OR REPLACE PIPE IOT_DB.BRONZE.iot_pipe
        AS
        COPY INTO IOT_DB.BRONZE.RAW_IOT_DATA (raw_payload)
        FROM (
            SELECT $1 FROM @iot_stage
        )
        FILE_FORMAT = (TYPE = 'JSON');
    """
)
